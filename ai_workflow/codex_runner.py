from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any


DEFAULT_TIMEOUT = 300


def _error(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _response_path(workspace, project: str, backend_name: str) -> Path:
    return workspace.outputs_dir / f"{project}_{backend_name}_response_latest.md"


def _display_path(workspace, path: Path) -> str:
    return path.relative_to(workspace.root).as_posix()


def _command_args(command: Any) -> list[str] | None:
    if isinstance(command, str):
        command = command.strip()
        return shlex.split(command, posix=False) if command else None
    if isinstance(command, list):
        args = [str(part).strip() for part in command if str(part).strip()]
        return args or None
    return None


def _timeout(value: Any) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float(DEFAULT_TIMEOUT)
    return parsed if parsed > 0 else float(DEFAULT_TIMEOUT)


def _merged_env(extra_env: Any) -> dict[str, str]:
    env = os.environ.copy()
    if isinstance(extra_env, dict):
        backend_env = {
            str(key): str(value)
            for key, value in extra_env.items()
            if key is not None and value is not None
        }
        env.update(backend_env)
    return env


def _codex_home_from_env(env: dict[str, str]) -> str:
    return str(env.get("CODEX_HOME", "")).strip()


def _validate_codex_home(path_value: str) -> str | None:
    if not path_value:
        return None

    codex_home = Path(path_value)
    if not codex_home.exists():
        return f"CODEX_HOME directory does not exist: {path_value}"
    if not codex_home.is_dir():
        return f"CODEX_HOME is not a directory: {path_value}"
    return None


def _codex_home_busy_hint(stderr: str) -> str:
    lowered = stderr.lower()
    markers = [
        "attempt to write a readonly database",
        "os error 5",
        "access is denied",
        "拒绝访问",
        "readonly database",
    ]
    if any(marker in lowered for marker in markers):
        return (
            "Hint: CODEX_HOME may have a permission, readonly database, or process-usage issue. "
            "Close other Codex processes and try again."
        )
    return ""


def _write_failure_response(
    response_path: Path,
    *,
    project: str,
    backend_name: str,
    command_display: str,
    exit_code: int | str,
    stderr: str,
    stdout: str = "",
    reason: str = "",
) -> None:
    lines = [
        "# Codex CLI 调用失败",
        "",
        f"项目：{project}",
        f"后端：{backend_name}",
        f"command：{command_display}",
        f"退出码：{exit_code}",
    ]
    if reason:
        lines.append(f"失败原因：{reason}")
    lines.extend(
        [
            f"stderr：{stderr.strip() if stderr else '-'}",
            f"stdout：{stdout.strip() if stdout else '-'}",
            "",
            "未获得 Codex CLI 有效输出",
            "",
        ]
    )
    response_path.write_text("\n".join(lines), encoding="utf-8")


def run_codex_cli(
    *,
    workspace,
    project: str,
    backend: dict[str, Any],
    prompt: str,
    prompt_path: Path,
) -> int:
    backend_name = str(backend.get("name", "")).strip() or "(unnamed)"
    command = backend.get("command")
    command_args = _command_args(command)
    command_display = " ".join(command_args) if command_args else str(command or "").strip()
    response_path = _response_path(workspace, project, backend_name)

    if not command_args:
        reason = "backend.command 为空"
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display="-",
            exit_code="未启动",
            stderr=reason,
            reason=reason,
        )
        return _error(reason)

    env = _merged_env(backend.get("env"))
    codex_home = _codex_home_from_env(env)
    if codex_home:
        print(f"CODEX_HOME: {codex_home}")

    codex_home_error = _validate_codex_home(codex_home)
    if codex_home_error:
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display=command_display,
            exit_code="未启动",
            stderr=codex_home_error,
            reason=codex_home_error,
        )
        return _error(codex_home_error)

    try:
        result = subprocess.run(
            command_args,
            input=prompt,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=_timeout(backend.get("timeout", DEFAULT_TIMEOUT)),
            env=env,
            cwd=str(workspace.root),
        )
    except FileNotFoundError:
        reason = "未找到 Codex CLI 命令，请检查是否已安装，或 command 是否在 PATH 中。"
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display=command_display,
            exit_code="未启动",
            stderr=reason,
            reason=reason,
        )
        return _error(reason)
    except UnicodeError as exc:
        reason = f"Codex CLI 输出解码失败：{exc}"
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display=command_display,
            exit_code="decode-error",
            stderr=reason,
            reason=reason,
        )
        return _error(reason)
    except subprocess.TimeoutExpired as exc:
        reason = "Codex CLI 调用超时"
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display=command_display,
            exit_code="timeout",
            stderr=str(exc.stderr or reason),
            stdout=str(exc.stdout or ""),
            reason=reason,
        )
        return _error(reason)

    if result.returncode != 0:
        busy_hint = _codex_home_busy_hint(result.stderr or "")
        stderr = result.stderr
        if busy_hint:
            stderr = f"{stderr.rstrip()}\n{busy_hint}" if stderr else busy_hint
        _write_failure_response(
            response_path,
            project=project,
            backend_name=backend_name,
            command_display=command_display,
            exit_code=result.returncode,
            stderr=stderr,
            stdout=result.stdout,
            reason="Codex CLI 返回非 0 退出码",
        )
        if stderr:
            print(stderr.strip(), file=sys.stderr)
        return 1

    response_path.write_text(result.stdout or "", encoding="utf-8")

    print(f"已使用后端: {backend_name}")
    print("后端类型: cli")
    print(f"command: {command_display}")
    print(f"Prompt 文件: {_display_path(workspace, prompt_path)}")
    print(f"Response 文件: {_display_path(workspace, response_path)}")
    return 0
