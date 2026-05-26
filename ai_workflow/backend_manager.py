from __future__ import annotations

from pathlib import Path
from typing import Any

from .api_runner import run_openai_compatible_api
from .codex_runner import run_codex_cli
from .commands import (
    _context_block,
    _error,
    _load_project_context,
    _load_yaml,
    _render_template,
    _template_name_for_target,
    _write_output,
)
from .core import Workspace


SUPPORTED_BACKEND_TYPES = {"manual", "api", "cli"}


def _prompt_output_path(workspace: Workspace, project: str) -> Path:
    return workspace.outputs_dir / f"{project}_prompt_latest.md"


def _response_output_path(workspace: Workspace, project: str, backend_name: str) -> Path:
    return workspace.outputs_dir / f"{project}_{backend_name}_response_latest.md"


def _display_path(workspace: Workspace, path: Path) -> str:
    return path.relative_to(workspace.root).as_posix()


def _configured_backends(config: dict[str, Any]) -> list[dict[str, Any]] | None:
    backends = config.get("ai_backends", [])
    if not isinstance(backends, list):
        return None
    return [backend for backend in backends if isinstance(backend, dict)]


def _find_backend(backends: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    for backend in backends:
        if str(backend.get("name", "")).strip() == name:
            return backend
    return None


def _render_prompt(
    workspace: Workspace,
    project: str,
    backend: dict[str, Any],
    task: str,
) -> tuple[str | None, int]:
    sections, code = _load_project_context(workspace, project)
    if code != 0:
        return None, code

    backend_name = str(backend.get("name", "")).strip() or ""
    target = str(backend.get("target", "")).strip() or backend_name
    if str(backend.get("type", "")).strip() == "cli" and not str(backend.get("target", "")).strip():
        target = "codex"
    template_name = _template_name_for_target(target)
    if not (workspace.templates_dir / template_name).exists():
        template_name = "manual.md"

    return _render_template(
        workspace,
        template_name,
        {
            "project_name": project,
            "target": target,
            "task": task,
            "context": _context_block(sections),
        },
    )


def _load_backend_for_name(
    workspace: Workspace,
    backend_name: str | None,
    *,
    default_key: str,
) -> tuple[dict[str, Any] | None, str | None, bool, int]:
    workspace.ensure_outputs_dir()
    config_path = workspace.config_path
    if not config_path.exists():
        return None, None, False, _error("未找到 config.yaml，请先创建配置文件。")

    config = _load_yaml(config_path)
    backends = _configured_backends(config)
    if backends is None:
        return None, None, False, _error("config.yaml 中的 ai_backends 必须是列表。")
    if not backends:
        return None, None, False, _error("config.yaml 中当前没有配置后端。")

    used_default = backend_name is None
    selected_name = backend_name or str(config.get(default_key, "")).strip()
    if not selected_name:
        return None, None, used_default, _error(f"未指定 backend，且 config.yaml 中没有设置 {default_key}。")

    backend = _find_backend(backends, selected_name)
    if backend is None:
        return None, selected_name, used_default, _error(f"未找到后端: {selected_name}")

    return backend, selected_name, used_default, 0


def run_backend(workspace: Workspace, project: str, backend_name: str | None, task: str) -> int:
    backend, selected_name, used_default, code = _load_backend_for_name(
        workspace,
        backend_name,
        default_key="default_backend",
    )
    if code != 0 or backend is None or selected_name is None:
        return code

    backend_type = str(backend.get("type", "")).strip()
    if backend_type not in SUPPORTED_BACKEND_TYPES:
        return _error(f"后端 {selected_name} 类型不支持: {backend_type}")

    if backend_type == "manual":
        return run_manual_backend(workspace, project, backend, task, used_default=used_default)
    if backend_type == "api":
        return run_api_backend(workspace, project, backend, task, used_default=used_default)
    if backend_type == "cli":
        return run_cli_backend(workspace, project, backend, task, used_default=used_default, execute=False)

    return _error(f"后端 {selected_name} 类型不支持: {backend_type}")


def run_codex_backend(
    workspace: Workspace,
    project: str,
    backend_name: str | None,
    task: str,
    *,
    execute: bool = False,
) -> int:
    backend, selected_name, used_default, code = _load_backend_for_name(
        workspace,
        backend_name,
        default_key="default_codex_backend",
    )
    if code != 0 or backend is None or selected_name is None:
        return code

    backend_type = str(backend.get("type", "")).strip()
    if backend_type != "cli":
        return _error(f"codex 命令只能使用 cli 类型后端，当前 {selected_name} 的类型是 {backend_type}。")
    return run_cli_backend(workspace, project, backend, task, used_default=used_default, execute=execute)


def run_manual_backend(
    workspace: Workspace,
    project: str,
    backend: dict[str, Any],
    task: str,
    *,
    used_default: bool = False,
) -> int:
    rendered, code = _render_prompt(workspace, project, backend, task)
    if code != 0 or rendered is None:
        return 1

    output_path = _prompt_output_path(workspace, project)
    _write_output(output_path, rendered)

    name = str(backend.get("name", "")).strip() or "(unnamed)"
    target = str(backend.get("target", "")).strip() or name
    if used_default:
        print(f"已使用默认后端: {name}")
    else:
        print(f"已使用后端: {name}")
    print("后端类型: manual")
    print(f"target: {target}")
    print(f"请复制到 {target} 使用。")
    print(f"Prompt 文件: {_display_path(workspace, output_path)}")
    print("不会调用 API 或 Codex CLI，也不会读取或显示任何真实 API Key。")
    return 0


def run_api_backend(
    workspace: Workspace,
    project: str,
    backend: dict[str, Any],
    task: str,
    *,
    used_default: bool = False,
) -> int:
    rendered, code = _render_prompt(workspace, project, backend, task)
    if code != 0 or rendered is None:
        return 1

    prompt_path = _prompt_output_path(workspace, project)
    _write_output(prompt_path, rendered)

    backend_name = str(backend.get("name", "")).strip() or "(unnamed)"
    response_path = _response_output_path(workspace, project, backend_name)
    if used_default:
        print(f"已使用默认后端: {backend_name}")
    else:
        print(f"已使用后端: {backend_name}")
    print("后端类型: api")
    print(f"provider: {str(backend.get('provider', '')).strip()}")
    print(f"model: {str(backend.get('model', '')).strip()}")
    print(f"Prompt 文件: {_display_path(workspace, prompt_path)}")
    print(f"Response 文件: {_display_path(workspace, response_path)}")

    return run_openai_compatible_api(
        workspace=workspace,
        project=project,
        backend=backend,
        prompt=rendered,
        prompt_path=prompt_path,
    )


def run_cli_backend(
    workspace: Workspace,
    project: str,
    backend: dict[str, Any],
    task: str,
    *,
    used_default: bool = False,
    execute: bool = False,
) -> int:
    rendered, code = _render_prompt(workspace, project, backend, task)
    if code != 0 or rendered is None:
        return 1

    prompt_path = _prompt_output_path(workspace, project)
    _write_output(prompt_path, rendered)

    backend_name = str(backend.get("name", "")).strip() or "(unnamed)"
    response_path = _response_output_path(workspace, project, backend_name)
    command = backend.get("command", "")
    if isinstance(command, list):
        command_display = " ".join(str(part) for part in command)
    else:
        command_display = str(command).strip()

    if used_default:
        print(f"已使用默认后端: {backend_name}")
    else:
        print(f"已使用后端: {backend_name}")
    print("后端类型: cli")
    print(f"command: {command_display}")
    print(f"Prompt 文件: {_display_path(workspace, prompt_path)}")
    print(f"Response 文件: {_display_path(workspace, response_path)}")

    if not execute:
        backend_env = backend.get("env") if isinstance(backend.get("env"), dict) else {}
        codex_home = str(backend_env.get("CODEX_HOME", "")).strip()
        print()
        print("PowerShell:")
        if codex_home:
            print(f'$env:CODEX_HOME="{codex_home}"')
        print(command_display)
        print()
        print(f"Copy the content of {_display_path(workspace, prompt_path)} into Codex.")
        print("Default mode does not execute Codex CLI via subprocess. Add --execute to force execution.")
        return 0

    return run_codex_cli(
        workspace=workspace,
        project=project,
        backend=backend,
        prompt=rendered,
        prompt_path=prompt_path,
    )
