# -*- coding: utf-8 -*-
"""QwenPaw tool plugin: compare .env key names without exposing values."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from qwenpaw.plugins import PluginContext, SDKError
from qwenpaw.plugins.tools import ToolContext, ToolResult, ToolSpec


KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class ParsedEnv:
    keys: list[str] = field(default_factory=list)
    duplicates: list[dict] = field(default_factory=list)
    malformed: list[dict] = field(default_factory=list)

    @property
    def key_set(self) -> set[str]:
        return set(self.keys)


def parse_env_keys(text: str) -> ParsedEnv:
    """Parse KEY=VALUE lines and retain only key names and line numbers.

    Values are deliberately never stored, logged, or returned.
    """
    result = ParsedEnv()
    seen: set[str] = set()
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if line_number == 1:
            line = line.lstrip("\ufeff")
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        if "=" not in line:
            result.malformed.append(
                {"line": line_number, "reason": "missing '='"}
            )
            continue
        key, _value = line.split("=", 1)
        key = key.strip()
        if not key:
            result.malformed.append(
                {"line": line_number, "reason": "empty key name"}
            )
            continue
        if not KEY_RE.fullmatch(key):
            result.malformed.append(
                {"line": line_number, "reason": "invalid key name"}
            )
            continue
        if key in seen:
            result.duplicates.append({"key": key, "line": line_number})
            continue
        seen.add(key)
        result.keys.append(key)
    return result


def compare_keys(left: ParsedEnv, right: ParsedEnv) -> dict:
    left_keys = left.key_set
    right_keys = right.key_set
    return {
        "left_count": len(left_keys),
        "right_count": len(right_keys),
        "common_count": len(left_keys & right_keys),
        "left_only": sorted(left_keys - right_keys),
        "right_only": sorted(right_keys - left_keys),
        "common": sorted(left_keys & right_keys),
        "left_duplicates": left.duplicates,
        "right_duplicates": right.duplicates,
        "left_malformed": left.malformed,
        "right_malformed": right.malformed,
    }


def _limited(items: list[str], limit: int) -> str:
    if not items:
        return "(none)"
    shown = items[:limit]
    text = ", ".join(shown)
    if len(items) > limit:
        text += f" ... (+{len(items) - limit} more)"
    return text


def render_report(diff: dict, *, max_keys: int = 50, show_common: bool = False) -> str:
    lines = [
        "Env key diff (keys only; values are never read into the report):",
        f"- left keys: {diff['left_count']}",
        f"- right keys: {diff['right_count']}",
        f"- common keys: {diff['common_count']}",
        f"- only in left: {len(diff['left_only'])}",
        f"  {_limited(diff['left_only'], max_keys)}",
        f"- only in right: {len(diff['right_only'])}",
        f"  {_limited(diff['right_only'], max_keys)}",
    ]
    if show_common:
        lines.append(f"- common: {_limited(diff['common'], max_keys)}")
    if diff["left_duplicates"] or diff["right_duplicates"]:
        lines.append("- duplicate keys:")
        for side, items in (
            ("left", diff["left_duplicates"]),
            ("right", diff["right_duplicates"]),
        ):
            for item in items[:max_keys]:
                lines.append(f"  - {side}: {item['key']} (line {item['line']})")
    if diff["left_malformed"] or diff["right_malformed"]:
        lines.append("- malformed lines:")
        for side, items in (
            ("left", diff["left_malformed"]),
            ("right", diff["right_malformed"]),
        ):
            for item in items[:max_keys]:
                lines.append(
                    f"  - {side} line {item['line']}: {item['reason']}"
                )
    return "\n".join(lines)


async def _read_text(call: ToolContext, path_text: str) -> str:
    path = await call.workspace_ops.resolve_path(path_text)
    return await call.resources.run_sync(
        path.read_text,
        encoding="utf-8-sig",
        errors="replace",
    )


async def env_key_diff(call: ToolContext, arguments: dict) -> ToolResult:
    left_path = str(arguments.get("left_path", "")).strip()
    right_path = str(arguments.get("right_path", "")).strip()
    if not left_path or not right_path:
        return ToolResult.text(
            "Error: left_path and right_path are both required.",
            is_error=True,
        )
    max_keys = arguments.get("max_keys", 50)
    if not isinstance(max_keys, int) or max_keys < 1 or max_keys > 500:
        max_keys = 50
    show_common = bool(arguments.get("show_common", False))
    try:
        left_text = await _read_text(call, left_path)
        right_text = await _read_text(call, right_path)
    except (SDKError, OSError, ValueError) as exc:
        return ToolResult.text(f"Error: {exc}", is_error=True)
    diff = compare_keys(
        parse_env_keys(left_text),
        parse_env_keys(right_text),
    )
    return ToolResult.text(
        render_report(diff, max_keys=max_keys, show_common=show_common)
    )


class Plugin:
    def register(self, context: PluginContext) -> None:
        context.register_tool(
            ToolSpec(
                name="env_key_diff",
                description=(
                    "Compare two .env files inside the current workspace by key "
                    "name only. Reports keys missing from either side, duplicate "
                    "keys, and malformed lines. Values are never returned or "
                    "logged. Prefer this over pasting .env contents into chat."
                ),
                input_schema={
                    "type": "object",
                    "properties": {
                        "left_path": {
                            "type": "string",
                            "description": "Path to the left .env file, relative to the workspace.",
                        },
                        "right_path": {
                            "type": "string",
                            "description": "Path to the right .env file, relative to the workspace.",
                        },
                        "max_keys": {
                            "type": "integer",
                            "description": "Maximum keys to list per section (default 50, max 500).",
                            "default": 50,
                            "minimum": 1,
                            "maximum": 500,
                        },
                        "show_common": {
                            "type": "boolean",
                            "description": "Also list common keys (default false).",
                            "default": False,
                        },
                    },
                    "required": ["left_path", "right_path"],
                    "additionalProperties": False,
                },
                handler=env_key_diff,
                enabled=True,
                tool_type="internal",
                icon="🔐",
                timeout=15.0,
            )
        )


plugin = Plugin()
