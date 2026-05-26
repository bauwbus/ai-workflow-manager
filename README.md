# ai-workflow-manager

本地 AI 工作流命令行中控台，用来统一管理不同 AI 工具的项目上下文、prompt、handoff 和后端配置。

## 当前版本

本项目第一阶段坚持 CLI-only，不包含 GUI 或 Web。

v0.1 支持上下文管理、prompt 生成、handoff 生成和后端配置展示；暂不实际调用 API 或 Codex CLI。

v0.2 增加 `ask` 分发框架，支持 manual backend，例如 Cursor、ChatGPT Web、VS Code 插件等。

v0.3 增加 OpenAI-compatible API backend，支持 `/v1/chat/completions` 风格服务。需要在 `config.yaml` 配置 `base_url`、`api_key_env`、`model`，并在系统环境变量中设置对应 Key。

v0.4 增加 Codex CLI backend。`codex` 命令是 cli backend 的快捷入口；未传 `--backend` 时读取 `config.yaml` 里的 `default_codex_backend`。

## 版本记录

v0.1: CLI-only context manager

已完成：
- list
- context
- prompt
- handoff
- backends

v0.2: manual ask

已完成：
- ask 支持 cursor、chatgpt_web 等 manual backend
- manual backend 只生成 prompt，不调用外部工具

v0.3: OpenAI-compatible API backend

已完成：
- ask 支持 api backend
- 支持 `base_url`、`api_key_env`、`model`
- API 调用失败会生成明确失败记录
- 不泄露 API Key

v0.4: Codex CLI backend dispatch

已完成：
- 支持 `codex` 快捷命令
- 支持 cli backend
- 支持 `CODEX_HOME` 注入
- Codex CLI 失败时生成明确失败记录
- stderr 保留，方便排查
- 不泄露 Key

v0.4.1: Codex CLI semi-manual stable mode

已完成：
- Codex CLI backend 默认使用 semi-manual 模式
- 默认只生成统一上下文 prompt，并显示正确的 `CODEX_HOME` 启动命令
- `--execute` 作为实验模式保留
- `--execute` 失败时继续生成明确失败记录并保留 stderr
- 不泄露 Key

当前 v0.4.1 作为稳定基线，不继续加入新功能。

## 验收结果

- 自动化测试：31 passed
- `list`、`context`、`prompt`、`handoff`、`backends` 已通过回归测试
- `ask` manual backend 已通过回归测试
- `ask` api backend 已通过失败分支测试，失败记录明确且不泄露 Key
- `codex` cli backend 默认 semi-manual 已通过回归测试
- `codex --execute` 已通过失败分支测试，stderr 保留且不泄露 Key

## 常用命令

```bash
python main.py list
python main.py context smart-car
python main.py prompt smart-car --target codex --task "优化 ROS2 黄色巡线算法"
python main.py handoff smart-car
python main.py backends

python main.py ask smart-car --backend cursor --task "检查代码结构"
python main.py ask smart-car --backend openai_proxy --task "整理当前项目问题"
python main.py ask smart-car --backend codex_normal --task "检查 ROS2 黄色巡线代码结构"

python main.py codex smart-car --task "检查 ROS2 黄色巡线代码结构"
python main.py codex smart-car --backend codex_normal --task "检查 ROS2 黄色巡线代码结构"
```

## 文件结构

- `config.yaml`：真实后端配置来源。
- `projects/<project>/`：项目上下文文件。
- `templates/`：prompt、context、handoff 模板。
- `outputs/`：自动创建，保存生成的 prompt、handoff、response。

## 后端类型

- `manual`：显示 `target`，只生成 prompt，不调用外部工具。
- `api`：显示 `provider`、`base_url`、`model`、`api_key_env`，不显示真实 API Key。
- `cli`：显示 `command`，用于调用本机 CLI 工具，目前主要面向 Codex CLI。

## Codex CLI Backend

v0.4 的 `codex` 命令本质上是 `ask` 命令的快捷形式，只接受 `type: cli` 的后端。未指定 `--backend` 时，会使用 `config.yaml` 中的 `default_codex_backend`。

Codex CLI 是交互式工具，在 Windows 上可能不适合被长期非交互式 `subprocess` 驱动。因此默认建议使用 semi-manual 模式：
- 管理器生成 `outputs/<project>_prompt_latest.md`。
- 管理器显示正确的 PowerShell 启动命令和 `CODEX_HOME`。
- 用户手动启动对应 Codex 账号后，把 prompt 文件内容复制给 Codex。

推荐使用方式：

```bash
python main.py codex smart-car --backend codex_proxy --task "检查 ROS2 黄色巡线代码结构"
```

然后复制终端显示的命令：

```powershell
$env:CODEX_HOME="C:\Users\21774\.codex-proxy"
codex.cmd
```

再把 `outputs/smart-car_prompt_latest.md` 里的内容复制进 Codex。

`--execute` 是实验模式。如果确实需要让管理器直接调用 Codex CLI，需要显式传 `--execute`：

```bash
python main.py codex smart-car --backend codex_proxy --task "检查 ROS2 黄色巡线代码结构" --execute
```

该模式可能受到 Codex CLI 自身状态数据库、权限、进程占用等因素影响。

示例配置：

```yaml
default_codex_backend: codex_proxy

ai_backends:
  - name: codex_normal
    type: cli
    command: codex
    env:
      CODEX_HOME: C:\Users\21774\.codex

  - name: codex_proxy
    type: cli
    command: codex.cmd
    timeout: 300
    env:
      CODEX_HOME: C:\Users\21774\.codex-proxy
```

默认 semi-manual 调用流程：
- 先根据项目上下文和任务生成 `outputs/<project>_prompt_latest.md`。
- 输出可复制的 PowerShell 命令，例如：

```powershell
$env:CODEX_HOME="C:\Users\21774\.codex-proxy"
codex.cmd
```

- 用户手动打开 Codex 后，将 prompt 文件内容复制进去。

`--execute` 调用流程：
- 先生成 `outputs/<project>_prompt_latest.md`。
- 使用 `os.environ.copy()` 继承当前环境，再用 backend `env` 覆盖 `CODEX_HOME`。
- 将 prompt 传给配置的 CLI 命令。
- CLI 成功时，将 stdout 写入 `outputs/<project>_<backend>_response_latest.md`。
- CLI 失败时，仍然生成 response 文件，并保留退出码、stderr 和 stdout，方便排查 Codex 权限或运行环境问题。

`env` 适合放 `CODEX_HOME` 这类运行环境变量；不要把真实 API Key 写进 `config.yaml`。

## 常见错误

- `command` 不在 PATH：提示未找到 Codex CLI 命令时，请检查 Codex CLI 是否已安装，或 `config.yaml` 里的 `command` 是否能在当前终端直接运行。
- `CODEX_HOME` 目录没有写权限：请确认 `CODEX_HOME` 指向的目录存在，并且当前 Windows 用户有读写权限。
- `attempt to write a readonly database`：通常表示 Codex 的状态数据库所在目录只读，或之前由其他权限运行后导致当前用户无法写入。
- Windows `拒绝访问` / `os error 5`：通常是目录权限、杀毒软件拦截、只读属性或被其他进程占用导致。优先检查 `CODEX_HOME`、临时目录和 Codex 状态目录权限。

## 已知问题

- 当前 `codex_proxy` 失败是本机 `CODEX_HOME` 权限 / readonly database 问题，不是 ai-workflow-manager 的分发逻辑问题。
- PowerShell `profile.ps1` 执行策略提示属于 shell 环境噪声，不是 ai-workflow-manager 逻辑错误。

真实 API Key 不会写入 `config.yaml`、终端输出或 `outputs/`。
