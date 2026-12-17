# env-key-diff

[中文](#中文文档) | [English](#english-documentation)

---

## 中文文档

### 这个项目是什么

`env-key-diff` 是一个 QwenPaw 插件，提供一个名为 `env_key_diff` 的工具。它用来比较两个 `.env` 文件的**键名**差异：哪些键只在左边有、哪些键只在右边有、哪些键重复、哪些行格式不对。

它最重要的特点是：**只比较键名，不返回、不记录、不显示任何值**。

### 为什么需要它

很多项目用 `.env` 文件保存配置，例如：

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
```

项目通常还会提供一个 `.env.example` 作为模板，告诉使用者需要填写哪些键。部署或升级时，经常需要确认：

- `.env` 是不是少了 `.env.example` 里的某个键？
- `.env` 是不是多了一些已经废弃的键？
- 两个环境（例如 `.env.staging` 和 `.env.production`）的键名是否一致？
- 有没有重复写同一个键，导致后面的值覆盖前面的值？

手动对比很麻烦，而且容易看漏。更麻烦的是，`.env` 里通常有密码、API Key、Token 等敏感值：

- 把两个 `.env` 文件直接贴进聊天窗口，值会进入模型上下文，可能被记录或泄露。
- 用普通的文本 diff 工具比较整行，输出里仍然会显示值。
- 用 `.env` 转 JSON 的工具，也会把值带进结果。

`env-key-diff` 只关心等号左边的键名。它会读取文件内容来解析键名，但值部分在解析时就被丢弃，不会进入报告、日志或模型上下文。

### 它做什么

1. 通过 QwenPaw 的工作区路径解析读取两个 `.env` 文件。
2. 逐行解析 `KEY=VALUE`，支持 `export KEY=VALUE`、注释、空行、UTF-8 BOM。
3. 只保留合法的键名，检查重复键和格式异常行。
4. 比较两边的键集合，输出：
   - 左边键数量、右边键数量、共同键数量；
   - 只在左边出现的键；
   - 只在右边出现的键；
   - 重复键及其行号；
   - 格式异常行及其行号、原因。
5. 可选列出共同键（默认不列，避免输出太长）。

### 它不做什么

- **不修改任何文件**，只读。
- **不返回值**，也不比较值是否相同、值是否正确。
- **不自动补全 `.env`**，不生成新文件。
- **不联网**，不访问外部服务。
- **不读取工作区之外的路径**（由 QwenPaw 的工作区路径解析限制）。
- **不处理 `.env` 之外的配置格式**（例如 YAML、JSON、TOML）。
- **一次只比较两个文件**；需要比较三个文件时，分两次调用即可。

### 适合谁

- 用 QwenPaw 部署应用、需要核对 `.env` 与 `.env.example` 的人。
- 需要对比不同环境 `.env` 键名的人。
- 不想把密钥值贴进聊天窗口的人。
- 想用 AI 助手做部署前检查的人。

### 环境要求

- QwenPaw `2.3.1` 或更高版本。
- 使用 QwenPaw 公开插件 SDK `1.2.0`。
- 不需要额外 Python 依赖。
- 不需要联网。

### 安装

1. 在 AgentScope Platform 的 Plugin 广场打开 `Env Key Diff` 页面，按平台提示安装到 QwenPaw。
2. 或者在 QwenPaw 的插件管理里安装本仓库打包的 ZIP 文件。
3. 安装后，如果工具列表里没有看到 `env_key_diff`，请到 Agent 设置 → 工具 中手动启用它。

> 插件安装后默认启用工具 `env_key_diff`。如果你的 QwenPaw 版本低于 2.3.1，插件可能无法加载；请先升级 QwenPaw。

### 在 QwenPaw 里怎么用

直接对 AI 助手说：

- 「帮我对比 `.env.example` 和 `.env` 的键名，不要显示值」
- 「检查 `.env` 比 `.env.example` 少了哪些键」
- 「对比 `.env.staging` 和 `.env.production` 的键名差异」
- 「看看 `.env` 里有没有重复的键」

AI 会调用 `env_key_diff` 工具，传入两个文件的路径。路径是相对于当前 QwenPaw 工作区的路径，例如 `.env.example`、`.env`、`config/.env.staging`。

### 工具参数

| 参数 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `left_path` | 是 | 字符串 | 左边 `.env` 文件的路径，相对于工作区 |
| `right_path` | 是 | 字符串 | 右边 `.env` 文件的路径，相对于工作区 |
| `max_keys` | 否 | 整数 | 每个列表最多显示多少个键，默认 50，范围 1–500 |
| `show_common` | 否 | 布尔 | 是否列出共同键，默认 `false` |

### 示例

假设左边 `.env.example` 是：

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
```

右边 `.env` 是：

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
REDIS_URL=redis://example
BAD LINE
FEATURE_FLAG=on
```

对 AI 说「对比 `.env.example` 和 `.env` 的键名」，工具会返回类似下面的报告：

```text
Env key diff (keys only; values are never read into the report):
- left keys: 3
- right keys: 4
- common keys: 3
- only in left: 0
  (none)
- only in right: 1
  REDIS_URL
- duplicate keys:
  - right: FEATURE_FLAG (line 6)
- malformed lines:
  - right line 5: missing '='
```

这段报告说明：

- 左边有 3 个键，右边有 4 个唯一键。
- 两边共同有 3 个键。
- 左边没有独有的键；右边多了一个 `REDIS_URL`。
- 右边第 6 行重复定义了 `FEATURE_FLAG`。
- 右边第 5 行 `BAD LINE` 没有等号，是格式异常行。
- 报告里没有任何值（例如 `postgres://example`、`redis://example` 都不会出现）。

### 安全与隐私

- **只读**：不会写文件、改文件、删文件。
- **只输出键名**：值在解析时被丢弃，不进入报告、日志或模型上下文。
- **工作区限制**：通过 QwenPaw 的工作区路径解析读取文件，拒绝工作区之外的路径。
- **离线**：不发起任何网络请求。
- **无第三方依赖**：只使用 Python 标准库和 QwenPaw 公开 SDK。
- **不读取环境变量值**：它只解析你指定的文件，不会去读系统环境变量。

> 注意：为了找到键名，插件必须读取文件内容。它不会把值保存下来或返回；但请仍然只在可信的 QwenPaw 实例中使用，并确认工作区权限。

### 为什么不用别的工具

| 工具 | 行为 | 为什么不够 |
| --- | --- | --- |
| 直接贴到聊天窗口 | 模型会看到完整内容 | 密钥值进入上下文，有泄露风险 |
| 普通文本 diff | 比较整行文本 | 输出里会显示值 |
| `Env Parser` 插件 | 把 `.env` 转成 JSON | 结果包含值，而且不做键位差异比较 |
| 手动对比 | 人眼逐行看 | 容易漏键，尤其是长文件 |

### 常见错误与解决办法

| 现象 | 可能原因 | 解决办法 |
| --- | --- | --- |
| 提示 `left_path and right_path are both required` | 没有传路径 | 确认两个参数都填了 |
| 提示路径不在工作区 | 路径指向了工作区外 | 把文件放到工作区，或使用工作区内的相对路径 |
| 提示文件不存在 | 路径写错、文件名写错 | 检查文件名和相对路径 |
| 工具列表里没有 `env_key_diff` | 插件未启用或未安装成功 | 到 Agent 设置 → 工具 中启用；检查 QwenPaw 版本是否 >= 2.3.1 |
| 插件安装/扫描未通过 | 平台安全扫描可能对读取 `.env` 敏感 | 等待平台审核；本插件只读且只输出键名，可在说明中解释用途 |
| 结果里出现格式异常行 | 该行没有 `=`，或键名不合法 | 修正 `.env` 文件后重试 |

### 仓库结构

```text
env-key-diff/
├── plugin.json
├── main.py
├── README.md
└── LICENSE
```

- `plugin.json`：插件清单，声明 id、名称、版本、入口、SDK 版本、能力等。
- `main.py`：插件实现，注册 `env_key_diff` 工具。
- `README.md`：本说明。
- `LICENSE`：Apache License 2.0。

### 开发与验证

- 工具实现使用 QwenPaw 公开 SDK `1.2.0` 的 `PluginContext`、`ToolContext`、`ToolResult`、`ToolSpec`。
- 文件路径通过 `workspace_ops.resolve_path()` 解析，拒绝工作区外路径。
- 读取文件使用 `resources.run_sync()`，避免阻塞事件循环。
- 开发时运行了 5 项单元测试（解析、重复/异常行、比较与报告不泄露值、路径必填、handler 不泄露值）。
- 发布包不包含测试目录；仓库只包含运行插件所需的文件。

### 版本与许可

- 当前版本：`1.0.0`
- 许可：Apache License 2.0（见 `LICENSE`）

### 常见问题（FAQ）

**问：插件会把我的密钥发给模型吗？**
不会。工具只返回键名、数量、重复键行号和格式异常行号；值不会被放进返回值。为了解析键名，插件会读取文件内容，但不会保存或输出值。

**问：能比较值的差异吗？**
不能。这个工具故意不比较值，避免泄露；它只回答「键是否对齐」。

**问：能自动帮我补全 `.env` 吗？**
不能。它只报告差异，不修改文件。你可以根据报告手动补键。

**问：支持 `.env.local`、`.env.staging` 等文件名吗？**
支持。只要路径在工作区内，文件名不影响解析。

**问：支持 `export KEY=VALUE` 吗？**
支持。会忽略 `export ` 前缀。

**问：支持 Windows 路径吗？**
支持工作区内的相对路径和绝对路径；推荐使用相对于工作区的路径，跨平台更稳定。

**问：需要联网吗？**
不需要。

---

## English Documentation

### What this project is

`env-key-diff` is a QwenPaw plugin that provides a tool named `env_key_diff`. It compares two `.env` files **by key name**: which keys exist only on the left, which exist only on the right, which keys are duplicated, and which lines are malformed.

Its most important property: **it compares key names only and never returns, logs, or displays values**.

### Why it is needed

Many projects keep configuration in `.env` files, for example:

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
```

Projects usually also ship a `.env.example` template that lists the keys users must fill in. During deployment or upgrades, you often need to check:

- Is `.env` missing a key from `.env.example`?
- Does `.env` contain obsolete extra keys?
- Do two environments (for example `.env.staging` and `.env.production`) have the same key names?
- Is a key defined twice, so a later value silently overrides an earlier one?

Doing this by eye is tedious and error-prone. Worse, `.env` files usually contain passwords, API keys, and tokens:

- Pasting both files into a chat window sends the values into the model context, where they may be logged or leaked.
- A normal text diff compares whole lines and still shows the values.
- A `.env`-to-JSON tool also brings values into the output.

`env-key-diff` only cares about the key name to the left of `=`. It reads the file to find key names, but the value part is discarded during parsing and never enters the report, logs, or model context.

### What it does

1. Reads two `.env` files through QwenPaw's workspace path resolution.
2. Parses `KEY=VALUE` lines, supporting `export KEY=VALUE`, comments, blank lines, and a UTF-8 BOM.
3. Keeps only valid key names, detects duplicate keys and malformed lines.
4. Compares the two key sets and reports:
   - left key count, right key count, common key count;
   - keys only on the left;
   - keys only on the right;
   - duplicate keys with line numbers;
   - malformed lines with line numbers and reasons.
5. Optionally lists common keys (off by default to keep output short).

### What it does not do

- **It does not modify any file.** It is read-only.
- **It does not return values**, compare values, or validate values.
- **It does not auto-fix `.env`** or generate a new file.
- **It does not use the network** or call external services.
- **It does not read paths outside the workspace** (enforced by QwenPaw's workspace path resolution).
- **It does not handle config formats other than `.env`** (YAML, JSON, TOML, etc.).
- **It compares two files at a time**; for three files, call it twice.

### Who it is for

- QwenPaw users deploying apps who need to check `.env` against `.env.example`.
- Users comparing key names across environments.
- Anyone who does not want to paste secret values into a chat window.
- Anyone who wants a pre-deployment check with an AI assistant.

### Requirements

- QwenPaw `2.3.1` or newer.
- QwenPaw public plugin SDK `1.2.0`.
- No extra Python dependencies.
- No network access required.

### Installation

1. Open the `Env Key Diff` page in the AgentScope Platform Plugin Market and install it into QwenPaw.
2. Or install the ZIP package from this repository through QwenPaw's plugin management.
3. After installation, if `env_key_diff` is not visible in the tool list, enable it under Agent Settings → Tools.

> The plugin enables the `env_key_diff` tool by default. If your QwenPaw version is older than 2.3.1, the plugin may fail to load; upgrade QwenPaw first.

### Using it in QwenPaw

Ask the AI assistant:

- "Compare the key names in `.env.example` and `.env`, and do not show values."
- "Which keys does `.env` have that `.env.example` does not?"
- "Compare key names in `.env.staging` and `.env.production`."
- "Check `.env` for duplicate keys."

The assistant calls `env_key_diff` with the two paths. Paths are relative to the current QwenPaw workspace, for example `.env.example`, `.env`, or `config/.env.staging`.

### Tool parameters

| Parameter | Required | Type | Description |
| --- | --- | --- | --- |
| `left_path` | Yes | string | Path to the left `.env` file, relative to the workspace |
| `right_path` | Yes | string | Path to the right `.env` file, relative to the workspace |
| `max_keys` | No | integer | Maximum keys listed per section; default 50, range 1–500 |
| `show_common` | No | boolean | Whether to list common keys; default `false` |

### Example

Suppose the left `.env.example` is:

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
```

and the right `.env` is:

```dotenv
APP_NAME=demo
DATABASE_URL=postgres://example
FEATURE_FLAG=on
REDIS_URL=redis://example
BAD LINE
FEATURE_FLAG=on
```

Ask "compare the key names in `.env.example` and `.env`", and the tool returns something like:

```text
Env key diff (keys only; values are never read into the report):
- left keys: 3
- right keys: 4
- common keys: 3
- only in left: 0
  (none)
- only in right: 1
  REDIS_URL
- duplicate keys:
  - right: FEATURE_FLAG (line 6)
- malformed lines:
  - right line 5: missing '='
```

This means:

- The left side has 3 keys; the right side has 4 unique keys.
- They share 3 keys.
- The left side has no unique keys; the right side has an extra `REDIS_URL`.
- Line 6 on the right defines `FEATURE_FLAG` twice.
- Line 5 on the right (`BAD LINE`) has no `=`, so it is malformed.
- No values appear in the report (for example, `postgres://example` and `redis://example` are absent).

### Safety and privacy

- **Read-only**: no writes, edits, or deletes.
- **Key names only**: values are discarded during parsing and never enter reports, logs, or the model context.
- **Workspace-limited**: file paths are resolved through QwenPaw's workspace path resolution and paths outside the workspace are rejected.
- **Offline**: no network requests.
- **No third-party dependencies**: only the Python standard library and the public QwenPaw SDK.
- **Does not read environment variable values**: it only parses the files you point it to; it does not inspect system environment variables.

> Note: to find key names, the plugin must read the file content. It does not store or return values, but still use it only in a trusted QwenPaw instance and check workspace permissions.

### Why not use another tool

| Tool | Behavior | Why it is not enough |
| --- | --- | --- |
| Paste into chat | The model sees the full content | Secret values enter the context and may leak |
| Normal text diff | Compares whole lines | Output still contains values |
| `Env Parser` plugin | Converts `.env` to JSON | Output contains values and does not compare key sets |
| Manual comparison | A human scans line by line | Easy to miss keys, especially in long files |

### Common errors and fixes

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `left_path and right_path are both required` | Missing path | Provide both parameters |
| Path is outside the workspace | Path points outside the workspace | Move the file into the workspace or use a relative path |
| File not found | Wrong path or filename | Check the filename and relative path |
| `env_key_diff` missing from the tool list | Plugin not enabled or not installed | Enable it under Agent Settings → Tools; check QwenPaw >= 2.3.1 |
| Plugin install/scan failed | The platform security scan may be sensitive to reading `.env` | Wait for platform review; the plugin is read-only and returns keys only |
| Malformed lines appear | A line has no `=` or an invalid key name | Fix the `.env` file and retry |

### Repository layout

```text
env-key-diff/
├── plugin.json
├── main.py
├── README.md
└── LICENSE
```

- `plugin.json`: plugin manifest (id, name, version, entry, SDK version, capabilities).
- `main.py`: plugin implementation, registers the `env_key_diff` tool.
- `README.md`: this document.
- `LICENSE`: Apache License 2.0.

### Development and validation

- The tool uses the public QwenPaw SDK `1.2.0` (`PluginContext`, `ToolContext`, `ToolResult`, `ToolSpec`).
- Paths are resolved with `workspace_ops.resolve_path()`, which rejects paths outside the workspace.
- File reads use `resources.run_sync()` to avoid blocking the event loop.
- During development, 5 unit tests were run (parsing, duplicate/malformed lines, comparison and report not leaking values, required paths, handler not leaking values).
- The release package does not include the test directory; the repository contains only the files needed to run the plugin.

### Version and license

- Current version: `1.0.0`
- License: Apache License 2.0 (see `LICENSE`)

### FAQ

**Does the plugin send my secrets to the model?**
No. The tool returns only key names, counts, duplicate line numbers, and malformed line numbers; values are not placed in the return value. The plugin reads the file to parse key names, but does not store or output values.

**Can it compare values?**
No. It deliberately does not compare values to avoid leaking them; it only answers whether the keys line up.

**Can it fill in `.env` for me?**
No. It only reports differences and never modifies files. Add the missing keys yourself based on the report.

**Does it support `.env.local`, `.env.staging`, etc.?**
Yes. As long as the path is inside the workspace, the filename does not matter.

**Does it support `export KEY=VALUE`?**
Yes. The `export ` prefix is ignored.

**Does it support Windows paths?**
Yes, for relative and absolute paths inside the workspace; relative paths are more portable.

**Does it need network access?**
No.
