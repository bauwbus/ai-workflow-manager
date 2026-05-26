from __future__ import annotations

import subprocess
from pathlib import Path

from ai_workflow.cli import run


def write_project(root: Path) -> None:
    project_dir = root / "projects" / "smart-car"
    project_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "project.md": "# Project\nSmart car project.\n",
        "environment.md": "# Environment\nWindows local, remote Ubuntu.\n",
        "current_status.md": "# Status\nLine tracking and YOLO integration.\n",
        "decisions.md": "# Decisions\nOpenCV, LAB + HSV, ROI, connected components.\n",
        "problems.md": "# Problems\nNeed shared AI context.\n",
        "commands.md": "# Commands\nros2 launch smart_car bringup.launch.py\n",
        "todo.md": "# Todo\nCheck line tracking code structure.\n",
        "ai_rules.md": "# AI Rules\nDo not leak API keys.\n",
    }
    for name, content in files.items():
        (project_dir / name).write_text(content, encoding="utf-8")


def write_templates(root: Path) -> None:
    templates_dir = root / "templates"
    templates_dir.mkdir(parents=True, exist_ok=True)
    (templates_dir / "codex.md").write_text("# Codex Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "manual.md").write_text("# Manual Prompt\n$task\n$context\n", encoding="utf-8")
    (templates_dir / "context.md").write_text("# $project_name\n$sections\n", encoding="utf-8")
    (templates_dir / "handoff.md").write_text("# $project_name handoff\n$project_background\n", encoding="utf-8")


def write_config(
    root: Path,
    *,
    command: str = "codex.cmd",
    backend_type: str = "cli",
    codex_proxy_home: str | None = None,
    codex_normal_home: str | None = None,
    create_codex_homes: bool = True,
) -> None:
    codex_proxy_home = codex_proxy_home or (root / ".codex-proxy").as_posix()
    codex_normal_home = codex_normal_home or (root / ".codex").as_posix()
    if create_codex_homes:
        Path(codex_proxy_home).mkdir(parents=True, exist_ok=True)
        Path(codex_normal_home).mkdir(parents=True, exist_ok=True)

    (root / "config.yaml").write_text(
        f"""
default_backend: cursor
default_codex_backend: codex_proxy
ai_backends:
  - name: cursor
    type: manual
    target: Cursor
  - name: codex_proxy
    type: {backend_type}
    command: {command}
    timeout: 9
    env:
      CODEX_HOME: {codex_proxy_home}
      FAKE_KEY: should-not-be-printed
  - name: codex_normal
    type: cli
    command: codex
    env:
      CODEX_HOME: {codex_normal_home}
""".lstrip(),
        encoding="utf-8",
    )


def test_ask_cli_backend_defaults_to_semi_manual_and_does_not_execute(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)

    def fake_run(args, **kwargs):
        raise AssertionError("default cli backend should not execute subprocess.run")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "ask",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check ROS2 yellow line tracking code structure",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    prompt_file = tmp_path / "outputs" / "smart-car_prompt_latest.md"
    response_file = tmp_path / "outputs" / "smart-car_codex_proxy_response_latest.md"
    assert exit_code == 0
    assert "codex_proxy" in captured.out
    assert "command: codex.cmd" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out
    assert "PowerShell:" in captured.out
    assert f'$env:CODEX_HOME="{(tmp_path / ".codex-proxy").as_posix()}"' in captured.out
    assert "codex.cmd" in captured.out
    assert "--execute" in captured.out
    assert "Copy the content of outputs/smart-car_prompt_latest.md into Codex." in captured.out
    assert "Default mode does not execute Codex CLI via subprocess." in captured.out
    assert prompt_file.exists()
    assert not response_file.exists()
    assert "should-not-be-printed" not in captured.out
    assert "should-not-be-printed" not in captured.err


def test_codex_execute_runs_command_and_saves_stdout(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    calls = {}
    inherited_keys = ["PATH", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP"]
    for key in inherited_keys:
        monkeypatch.setenv(key, f"inherited-{key}")

    def fake_run(
        args,
        *,
        input=None,
        text=None,
        encoding=None,
        errors=None,
        capture_output=None,
        timeout=None,
        env=None,
        cwd=None,
    ):
        calls["args"] = args
        calls["input"] = input
        calls["text"] = text
        calls["encoding"] = encoding
        calls["errors"] = errors
        calls["capture_output"] = capture_output
        calls["timeout"] = timeout
        calls["env"] = env
        calls["cwd"] = cwd
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="Codex output\n", stderr="")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check ROS2 yellow line tracking code structure",
            "--execute",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    prompt_file = tmp_path / "outputs" / "smart-car_prompt_latest.md"
    response_file = tmp_path / "outputs" / "smart-car_codex_proxy_response_latest.md"
    assert exit_code == 0
    assert "codex_proxy" in captured.out
    assert "command: codex.cmd" in captured.out
    assert "outputs/smart-car_prompt_latest.md" in captured.out
    assert "outputs/smart-car_codex_proxy_response_latest.md" in captured.out
    assert calls["args"] == ["codex.cmd"]
    assert "Codex Prompt" in calls["input"]
    assert "check ROS2 yellow line tracking code structure" in calls["input"]
    assert calls["text"] is True
    assert calls["encoding"] == "utf-8"
    assert calls["errors"] == "replace"
    assert calls["capture_output"] is True
    assert calls["timeout"] == 9
    assert calls["env"]["CODEX_HOME"] == (tmp_path / ".codex-proxy").as_posix()
    for key in inherited_keys:
        assert calls["env"][key] == f"inherited-{key}"
    assert calls["cwd"] == str(tmp_path)
    assert f"CODEX_HOME: {(tmp_path / '.codex-proxy').as_posix()}" in captured.out
    assert prompt_file.exists()
    assert response_file.read_text(encoding="utf-8") == "Codex output\n"
    assert "should-not-be-printed" not in captured.out
    assert "should-not-be-printed" not in captured.err


def test_codex_normal_uses_own_codex_home_when_execute_is_set(tmp_path, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)
    calls = {}

    def fake_run(args, **kwargs):
        calls["env"] = kwargs["env"]
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="normal", stderr="")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_normal",
            "--task",
            "check",
            "--execute",
        ],
        root=tmp_path,
    )

    assert exit_code == 0
    assert calls["env"]["CODEX_HOME"] == (tmp_path / ".codex").as_posix()
    assert calls["env"]["CODEX_HOME"] != (tmp_path / ".codex-proxy").as_posix()


def test_cli_backend_fails_before_execute_when_codex_home_missing(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    missing_home = (tmp_path / "missing-codex-home").as_posix()
    write_config(tmp_path, codex_proxy_home=missing_home, create_codex_homes=False)

    def fake_run(args, **kwargs):
        raise AssertionError("subprocess.run should not be called when CODEX_HOME is missing")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check",
            "--execute",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    response_file = tmp_path / "outputs" / "smart-car_codex_proxy_response_latest.md"
    response_text = response_file.read_text(encoding="utf-8")
    assert exit_code != 0
    assert "CODEX_HOME" in captured.err
    assert missing_home in captured.err
    assert "CODEX_HOME" in response_text
    assert missing_home in response_text


def test_cli_backend_does_not_probe_write_permission_before_execute(tmp_path, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    codex_home = tmp_path / ".codex-proxy"
    codex_home.mkdir()
    write_config(tmp_path, codex_proxy_home=codex_home.as_posix(), create_codex_homes=False)

    original_write_text = Path.write_text

    def blocked_probe_write_text(self, *args, **kwargs):
        if self.name.startswith(".ai-workflow-manager-write-test"):
            raise AssertionError("CODEX_HOME write probe should not run before launching Codex")
        return original_write_text(self, *args, **kwargs)

    calls = {}

    def fake_run(args, **kwargs):
        calls["ran"] = True
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="ok", stderr="")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)
    monkeypatch.setattr(Path, "write_text", blocked_probe_write_text)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check",
            "--execute",
        ],
        root=tmp_path,
    )

    assert exit_code == 0
    assert calls["ran"] is True


def test_codex_command_uses_default_codex_backend_in_semi_manual_mode(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)

    def fake_run(args, **kwargs):
        raise AssertionError("default codex command should not execute subprocess.run")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--task",
            "check ROS2 yellow line tracking code structure",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "codex_proxy" in captured.out
    assert "PowerShell:" in captured.out


def test_codex_command_rejects_non_cli_backend(tmp_path, capsys):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path, backend_type="api")

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    assert exit_code != 0
    assert "codex_proxy" in captured.err
    assert "cli" in captured.err


def test_execute_writes_failure_record_when_command_missing(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path, command="missing-codex-command")

    def fake_run(args, **kwargs):
        raise FileNotFoundError()

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check",
            "--execute",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    response_file = tmp_path / "outputs" / "smart-car_codex_proxy_response_latest.md"
    text = response_file.read_text(encoding="utf-8")
    assert exit_code != 0
    assert "Codex CLI" in captured.err
    assert "Codex CLI" in text
    assert "should-not-be-printed" not in text


def test_execute_writes_failure_record_when_command_returns_nonzero(tmp_path, capsys, monkeypatch):
    write_project(tmp_path)
    write_templates(tmp_path)
    write_config(tmp_path)

    def fake_run(args, **kwargs):
        return subprocess.CompletedProcess(args=args, returncode=23, stdout="partial", stderr="bad stderr")

    import ai_workflow.codex_runner as codex_runner

    monkeypatch.setattr(codex_runner.subprocess, "run", fake_run)

    exit_code = run(
        [
            "codex",
            "smart-car",
            "--backend",
            "codex_proxy",
            "--task",
            "check",
            "--execute",
        ],
        root=tmp_path,
    )

    captured = capsys.readouterr()
    response_file = tmp_path / "outputs" / "smart-car_codex_proxy_response_latest.md"
    text = response_file.read_text(encoding="utf-8")
    assert exit_code != 0
    assert "Codex CLI" in text
    assert "23" in text
    assert "bad stderr" in text
    assert "bad stderr" in captured.err
