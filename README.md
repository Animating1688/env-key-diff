# env-key-diff

QwenPaw tool plugin that compares two `.env` files **by key name only**.

## Why

Deploying an app with `.env.example` and `.env` often leaves a key missing or
extra. Pasting both files into chat leaks secrets to the model context. This
tool resolves both files inside the workspace, compares key names, and returns
only key names, counts, and line numbers for duplicates/malformed lines.

## Safety

- Read-only; never writes files.
- Never returns, logs, or stores values.
- Only resolves paths inside the bound workspace/projects.
- Offline; no network access.
- Requires QwenPaw 2.3.1+ (public plugin SDK 1.2.0).

## Tool

`env_key_diff(left_path, right_path, max_keys=50, show_common=false)`

## Tests

```bash
python3 -m unittest discover -s tests -v
```
