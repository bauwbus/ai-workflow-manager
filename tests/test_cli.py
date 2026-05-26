from __future__ import annotations

from pathlib import Path

from ai_workflow.cli import run


PROJECT_FILES = {
    "project.md": "# 项目背景\nsmart-car\n",
    "environment.md": "# 开发环境\nUbuntu\n",
    "current_status.md": "# 当前进度\n进行中\n",
    "decisions.md": "# 已确定技术方案\nOpenCV\n",
    "problems.md": "# 当前问题\n黄色赛道\n",
    "commands.md": "# 常用命令\nros2 launch smart_car bringup.launch.py\n",
    "todo.md": "# 下一步任务\n优化\n",
    "ai_rules.md": "# AI 协作规则\n先读上下文\n",
}


TEMPLATE_FILES = {
    "context.md": "# $project_name 项目上下文\n\n说明：\n以下内容按固定文件顺序汇总，供 AI 助手直接阅读。\n\n$sections\n",
    "prompt.md": "# Prompt for $project_name\n\nTarget: $target\n\nTask:\n$task\n\nContext:\n$context\n",
    "cursor.md": (
        "# Cursor Prompt\n\n"
        "你是我的本地 Cursor 编程助手。\n"
        "请先阅读项目上下文，不要重复询问已写清楚的信息。\n\n"
        "任务：\n$task\n\n"
        "项目上下文：\n$context\n"
    ),
    "chatgpt_web.md": (
        "# ChatGPT Web Prompt\n\n"
        "你是我的本地 ChatGPT Web 编程助手。\n"
        "请先阅读项目上下文，不要重复询问已写清楚的信息。\n\n"
        "任务：\n$task\n\n"
        "项目上下文：\n$context\n"
    ),
    "manual.md": (
        "# Manual Prompt\n\n"
        "任务：\n$task\n\n"
        "项目上下文：\n$context\n"
    ),
    "codex.md": (
        "# Codex Prompt\n\n"
        "你是我的本地 Codex CLI 编程助手。\n\n"
        "请先阅读项目上下文，不要重复询问上下文里已经写清楚的信息。\n"
        "修改代码前，请先说明你准备检查哪些文件，以及为什么要看这些文件。\n"
        "不要随意做大规模重构，优先沿用现有结构和现有命名。\n"
        "如果信息不足，请基于现有上下文做合理假设，并明确说明这些假设。\n"
        "修改完成后，请说明改了什么、为什么改、怎么测试。\n\n"
        "任务：\n$task\n\n"
        "项目上下文：\n$context\n"
    ),
    "handoff.md": (
        "# $project_name 项目交接包\n\n"
        "说明：\n"
        "这是一份给 AI 助手使用的项目交接文件。\n"
        "请先阅读完整上下文，再根据用户的新任务继续工作。\n"
        "不要重复询问已经写在上下文里的信息。\n\n"
        "## 项目背景\n$project_background\n\n"
        "## 开发环境\n$development_environment\n\n"
        "## 当前进度\n$current_progress\n\n"
        "## 已确定技术方案\n$technical_decisions\n\n"
        "## 当前问题\n$current_problems\n\n"
        "## 常用命令\n$common_commands\n\n"
        "## 下一步任务\n$next_tasks\n\n"
        "## AI 协作规则\n$ai_collab_rules\n\n"
        "## 给下一位 AI 的工作建议\n$suggested_work\n"
    ),
}


def write_project(root: Path, name: str = "smart-car") -> None:
    project_dir = root / "projects" / name
    project_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in PROJECT_FILES.items():
        (project_dir / filename).write_text(content, encoding="utf-8")


def write_templates(root: Path, missing: set[str] | None = None) -> None:
    templates_dir = root / "templates"
    templates_dir.mkdir(parents=True, exist_ok=True)
    for filename, content in TEMPLATE_FILES.items():
        if missing and filename in missing:
            continue
        (templates_dir / filename).write_text(content, encoding="utf-8")


def write_config(root: Path, content: str) -> None:
    (root / "config.yaml").write_text(content, encoding="utf-8")


def write_backend_config(root: Path) -> None:
    write_config(
        root,
        """
default_backend: cursor
ai_backends:
  - name: cursor
    type: manual
    target: Cursor
  - name: chatgpt_web
    type: manual
    target: ChatGPT Web
  - name: codex_normal
    type: cli
    command: codex
  - name: openai_proxy
    type: api
    provider: openai
    base_url: https://api.example.com/v1
    model: gpt-4.1
    temperature: 0.2
    timeout: 7
    api_key_env: OPENAI_API_KEY
    api_key: super-secret-value
""".lstrip(),
    )


def test_list_shows_project_names_and_creates_outputs(tmp_path, capsys):
    write_project(tmp_path)

    exit_code = run(["list"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "项目列表" in captured.out
    assert "smart-car" in captured.out
    assert (tmp_path / "outputs").exists()


def test_context_combines_required_project_files(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)

    exit_code = run(["context", "smart-car"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "smart-car 项目上下文" in captured.out
    assert "project.md" in captured.out
    assert "Ubuntu" in captured.out
    assert "ai_rules.md" in captured.out
    assert not (tmp_path / "outputs" / "smart-car.context.txt").exists()


def test_prompt_uses_codex_template_when_target_is_codex(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)

    exit_code = run(
        [
            "prompt",
            "smart-car",
            "--target",
            "codex",
            "--task",
            "优化 ROS2 黄色巡线算法",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Codex Prompt" in captured.out
    assert "你是我的本地 Codex CLI 编程助手" in captured.out
    assert "优化 ROS2 黄色巡线算法" in captured.out
    assert (tmp_path / "outputs" / "smart-car_prompt_latest.md").exists()


def test_handoff_uses_structured_sections(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)

    exit_code = run(["handoff", "smart-car"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "smart-car 项目交接包" in captured.out
    assert "## 项目背景" in captured.out
    assert "## 开发环境" in captured.out
    assert "## AI 协作规则" in captured.out
    assert "\n# 项目背景\n" not in captured.out
    assert (tmp_path / "outputs" / "smart-car_handoff.md").exists()


def test_backends_reads_real_config_and_hides_api_key(tmp_path, capsys):
    write_config(
        tmp_path,
        """
ai_backends:
  - name: codex_normal
    type: cli
    command: codex
  - name: openai_proxy
    type: api
    provider: openai
    base_url: https://api.example.com/v1
    model: gpt-4.1
    api_key_env: OPENAI_API_KEY
    api_key: super-secret-value
  - name: cursor
    type: manual
    target: Cursor
""".lstrip(),
    )

    exit_code = run(["backends"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "后端配置" in captured.out
    assert "codex_normal" in captured.out
    assert "类型: cli" in captured.out
    assert "命令: codex" in captured.out
    assert "openai_proxy" in captured.out
    assert "类型: api" in captured.out
    assert "提供方: openai" in captured.out
    assert "基础地址: https://api.example.com/v1" in captured.out
    assert "模型: gpt-4.1" in captured.out
    assert "api_key_env: OPENAI_API_KEY" in captured.out
    assert "super-secret-value" not in captured.out
    assert "api_key:" not in captured.out
    assert "cursor" in captured.out
    assert "类型: manual" in captured.out
    assert "目标: Cursor" in captured.out


def test_backends_missing_config_prompts_creation(tmp_path, capsys):
    exit_code = run(["backends"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "config.yaml" in captured.err
    assert "创建" in captured.err


def test_backends_empty_list_reports_no_backends(tmp_path, capsys):
    write_config(tmp_path, "ai_backends: []\n")

    exit_code = run(["backends"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "当前没有配置后端" in captured.out


def test_context_missing_project_is_friendly(tmp_path, capsys):
    write_templates(tmp_path)

    exit_code = run(["context", "smart-car"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "smart-car" in captured.err
    assert "不存在" in captured.err


def test_context_missing_template_is_friendly(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path, missing={"context.md"})

    exit_code = run(["context", "smart-car"], root=tmp_path)

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "context.md" in captured.err
    assert "模板" in captured.err


def test_ask_uses_manual_backend_and_saves_prompt(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "cursor",
            "--task",
            "检查 ROS2 黄色巡线代码结构",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    output_file = tmp_path / "outputs" / "smart-car_prompt_latest.md"
    assert exit_code == 0
    assert "已使用后端: cursor" in captured.out
    assert "后端类型: manual" in captured.out
    assert "请复制到 Cursor 使用。" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out
    assert output_file.exists()
    assert "Cursor Prompt" in output_file.read_text(encoding="utf-8")
    assert "检查 ROS2 黄色巡线代码结构" in output_file.read_text(encoding="utf-8")


def test_ask_uses_default_backend_when_backend_is_omitted(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--task",
            "优化 ROS2 黄色巡线算法",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "已使用默认后端: cursor" in captured.out
    assert "请复制到 Cursor 使用。" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out


def test_ask_uses_chatgpt_web_template(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "chatgpt_web",
            "--task",
            "整理当前项目问题",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    output_file = tmp_path / "outputs" / "smart-car_prompt_latest.md"
    assert exit_code == 0
    assert "已使用后端: chatgpt_web" in captured.out
    assert "后端类型: manual" in captured.out
    assert "请复制到 ChatGPT Web 使用。" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out
    assert "ChatGPT Web Prompt" in output_file.read_text(encoding="utf-8")


def test_ask_reports_missing_backend_friendly_message(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "missing_backend",
            "--task",
            "检查 ROS2 黄色巡线代码结构",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "未找到后端" in captured.err
    assert "missing_backend" in captured.err


def test_ask_reports_unsupported_backend_type_friendly_message(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(
        tmp_path,
        """
default_backend: strange_backend
ai_backends:
  - name: strange_backend
    type: strange
    target: Strange Tool
""".lstrip(),
    )

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--task",
            "检查 ROS2 黄色巡线代码结构",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "不受支持" in captured.err or "不支持" in captured.err
    assert "strange_backend" in captured.err


def test_ask_cli_backend_enters_cli_branch_in_semi_manual_mode(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "codex_normal",
            "--task",
            "检查 ROS2 黄色巡线代码结构",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    response_file = tmp_path / "outputs" / "smart-car_codex_normal_response_latest.md"
    assert exit_code == 0
    assert "后端类型: cli" in captured.out
    assert "codex_normal" in captured.out
    assert "PowerShell:" in captured.out
    assert "--execute" in captured.out
    assert not response_file.exists()


def test_ask_api_backend_with_missing_env_var_is_friendly(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_backend_config(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "整理当前项目问题",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "OPENAI_API_KEY" in captured.err
    assert "未设置环境变量" in captured.err
    assert "super-secret-value" not in captured.err
    assert "Traceback" not in captured.err


def test_ask_api_backend_calls_openai_compatible_endpoint_and_saves_response(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(
        tmp_path,
        """
default_backend: openai_proxy
ai_backends:
  - name: openai_proxy
    type: api
    provider: openai
    base_url: https://proxy.example.com/v1/
    model: gpt-4.1
    temperature: 0.3
    timeout: 8
    api_key_env: OPENAI_API_KEY
""".lstrip(),
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    captured_request = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": "整理完成。\n"
                        }
                    }
                ]
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        captured_request["url"] = url
        captured_request["headers"] = headers
        captured_request["json"] = json
        captured_request["timeout"] = timeout
        return FakeResponse()

    import ai_workflow.api_runner as api_runner

    monkeypatch.setattr(api_runner.requests, "post", fake_post)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "整理当前项目问题",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    prompt_file = tmp_path / "outputs" / "smart-car_prompt_latest.md"
    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    assert exit_code == 0
    assert "已使用后端: openai_proxy" in captured.out
    assert "后端类型: api" in captured.out
    assert "provider: openai" in captured.out
    assert "model: gpt-4.1" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out
    assert "outputs/smart-car_openai_proxy_response_latest.md" in captured.out
    assert captured_request["url"] == "https://proxy.example.com/v1/chat/completions"
    assert captured_request["headers"]["Authorization"] == "Bearer test-secret"
    assert captured_request["json"]["model"] == "gpt-4.1"
    assert captured_request["json"]["temperature"] == 0.3
    assert captured_request["timeout"] == 8
    assert captured_request["json"]["messages"][0]["role"] == "system"
    assert captured_request["json"]["messages"][1]["role"] == "user"
    assert "整理当前项目问题" in captured_request["json"]["messages"][1]["content"]
    assert prompt_file.exists()
    assert response_file.exists()
    assert "整理完成。" in response_file.read_text(encoding="utf-8")
