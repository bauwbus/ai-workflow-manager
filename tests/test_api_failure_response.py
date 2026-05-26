from __future__ import annotations

from pathlib import Path

from ai_workflow.cli import run


def write_project(root: Path) -> None:
    project_dir = root / "projects" / "smart-car"
    project_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "project.md": "# smart-car\nROS2 智能车项目。\n",
        "environment.md": "# 开发环境\nWindows 本地开发，远程 Ubuntu 运行和调试。\n",
        "current_status.md": "# 当前进度\n使用 YOLO + OpenCV 做黄色赛道巡线。\n",
        "decisions.md": "# 已确定方案\nLAB + HSV 双验证，ROI 限制，最大连通域和中心线扫描。\n",
        "problems.md": "# 当前问题\n需要避免 API 失败时生成看起来像正常结果的文件。\n",
        "commands.md": "# 常用命令\nros2 launch smart_car bringup.launch.py\n",
        "todo.md": "# 下一步\n继续稳定 30Hz 左右的处理频率。\n",
        "ai_rules.md": "# AI 协作规则\n优先复用上下文，不要重复询问已写明的信息。\n",
    }
    for name, content in files.items():
        (project_dir / name).write_text(content, encoding="utf-8")


def write_templates(root: Path) -> None:
    templates_dir = root / "templates"
    templates_dir.mkdir(parents=True, exist_ok=True)
    (templates_dir / "manual.md").write_text("# Manual Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "cursor.md").write_text("# Cursor Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "chatgpt_web.md").write_text("# ChatGPT Web Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "codex.md").write_text("# Codex Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "context.md").write_text("# $project_name\n$sections\n", encoding="utf-8")
    (templates_dir / "handoff.md").write_text(
        "# $project_name 项目交接包\n\n## 项目背景\n$project_background\n",
        encoding="utf-8",
    )


def write_config(root: Path) -> None:
    (root / "config.yaml").write_text(
        """
default_backend: openai_proxy
ai_backends:
  - name: openai_proxy
    type: api
    provider: openai
    base_url: https://proxy.example.com/v1/
    model: gpt-4.1
    temperature: 0.2
    timeout: 8
    api_key_env: OPENAI_API_KEY
""".lstrip(),
        encoding="utf-8",
    )


def assert_failure_record(response_file: Path, expected_reason: str) -> None:
    text = response_file.read_text(encoding="utf-8")
    assert "API 调用失败" in text
    assert "失败原因：" in text
    assert expected_reason in text
    assert "未获得模型有效回复" in text
    assert "Authorization" not in text
    assert "Bearer" not in text
    assert "super-secret-value" not in text


def test_api_backend_writes_failure_record_when_env_var_missing(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "检查失败记录",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert response_file.exists()
    assert_failure_record(response_file, "未设置环境变量 OPENAI_API_KEY")
    assert "Traceback" not in captured.err
    assert "super-secret-value" not in captured.err


def test_api_backend_writes_failure_record_for_timeout(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    import ai_workflow.api_runner as api_runner

    def raise_timeout(*args, **kwargs):
        raise api_runner.requests.exceptions.Timeout("timeout")

    monkeypatch.setattr(api_runner.requests, "post", raise_timeout)

    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "检查失败记录",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert_failure_record(response_file, "网络请求超时")
    assert "Traceback" not in captured.err
    assert "test-secret" not in captured.err


def test_api_backend_writes_failure_record_for_http_error(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    import ai_workflow.api_runner as api_runner

    class FakeResponse:
        status_code = 500

        def json(self):
            return {}

    monkeypatch.setattr(api_runner.requests, "post", lambda *args, **kwargs: FakeResponse())

    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "检查失败记录",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert_failure_record(response_file, "HTTP 状态码 500")
    assert "Traceback" not in captured.err


def test_api_backend_writes_failure_record_for_invalid_json(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    import ai_workflow.api_runner as api_runner

    class FakeResponse:
        status_code = 200

        def json(self):
            raise ValueError("bad json")

    monkeypatch.setattr(api_runner.requests, "post", lambda *args, **kwargs: FakeResponse())

    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "检查失败记录",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert_failure_record(response_file, "响应 JSON 解析失败")
    assert "Traceback" not in captured.err


def test_api_backend_writes_failure_record_for_missing_content(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test-secret")

    import ai_workflow.api_runner as api_runner

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"choices": [{}]}

    monkeypatch.setattr(api_runner.requests, "post", lambda *args, **kwargs: FakeResponse())

    response_file = tmp_path / "outputs" / "smart-car_openai_proxy_response_latest.md"
    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "openai_proxy",
            "--task",
            "检查失败记录",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert_failure_record(response_file, "响应里没有 choices/message/content")
    assert "Traceback" not in captured.err
