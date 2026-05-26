from __future__ import annotations

import sys
from pathlib import Path
from string import Template
from typing import Any

import yaml

from .core import PROJECT_FILES, Workspace


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _write_output(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def _error(message: str) -> int:
    print(message, file=sys.stderr)
    return 1


def _load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(_read_text(path))
    return data if isinstance(data, dict) else {}


def _project_dir(workspace: Workspace, project: str) -> Path:
    return workspace.projects_dir / project


def _load_project_context(workspace: Workspace, project: str) -> tuple[list[tuple[str, str]], int]:
    project_dir = _project_dir(workspace, project)
    if not project_dir.exists():
        return [], _error(f"项目不存在: {project}")
    if not project_dir.is_dir():
        return [], _error(f"项目路径不是目录: {project}")

    sections: list[tuple[str, str]] = []
    for filename in PROJECT_FILES:
        file_path = project_dir / filename
        if not file_path.exists():
            return [], _error(f"项目 {project} 缺少文件: {filename}")
        sections.append((filename, _read_text(file_path).strip()))
    return sections, 0


def _render_template(workspace: Workspace, template_name: str, variables: dict[str, str]) -> tuple[str | None, int]:
    template_path = workspace.templates_dir / template_name
    if not template_path.exists():
        return None, _error(f"模板不存在: {template_name}")
    template = Template(_read_text(template_path))
    return template.safe_substitute(variables), 0


def _template_name_for_target(target: str) -> str:
    normalized = target.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "api": "api.md",
        "chatgpt": "chatgpt_web.md",
        "chatgpt_web": "chatgpt_web.md",
        "chatgptweb": "chatgpt_web.md",
        "codex": "codex.md",
        "cursor": "cursor.md",
        "manual": "manual.md",
    }
    return aliases.get(normalized, f"{normalized}.md")


def _context_block(sections: list[tuple[str, str]]) -> str:
    parts: list[str] = []
    for filename, text in sections:
        parts.append(f"## {filename}\n{text}".rstrip())
    return "\n\n".join(parts)


def _strip_leading_h1(text: str) -> str:
    lines = text.splitlines()
    if not lines:
        return text

    first_nonempty = 0
    while first_nonempty < len(lines) and not lines[first_nonempty].strip():
        first_nonempty += 1
    if first_nonempty >= len(lines):
        return text

    if lines[first_nonempty].lstrip().startswith("# "):
        lines = lines[:first_nonempty] + lines[first_nonempty + 1 :]
        while lines and not lines[0].strip():
            lines.pop(0)
    return "\n".join(lines).strip()


def list_projects(workspace: Workspace) -> int:
    workspace.ensure_outputs_dir()
    projects_dir = workspace.projects_dir
    print("项目列表")
    if not projects_dir.exists():
        print("没有找到 projects 目录。请先创建项目。")
        return 0

    names = sorted([p.name for p in projects_dir.iterdir() if p.is_dir()])
    if not names:
        print("当前没有项目。")
        return 0

    for name in names:
        print(f"- {name}")
    return 0


def context(workspace: Workspace, project: str) -> int:
    sections, code = _load_project_context(workspace, project)
    if code != 0:
        return code

    rendered, code = _render_template(
        workspace,
        "context.md",
        {
            "project_name": project,
            "sections": _context_block(sections),
        },
    )
    if code != 0 or rendered is None:
        return 1

    print(rendered)
    return 0


def prompt(workspace: Workspace, project: str, target: str, task: str) -> int:
    workspace.ensure_outputs_dir()
    sections, code = _load_project_context(workspace, project)
    if code != 0:
        return code

    context_text = _context_block(sections)
    template_name = _template_name_for_target(target)
    template_path = workspace.templates_dir / template_name
    if not template_path.exists():
        template_name = "prompt.md"

    rendered, code = _render_template(
        workspace,
        template_name,
        {
            "project_name": project,
            "target": target,
            "task": task,
            "context": context_text,
        },
    )
    if code != 0 or rendered is None:
        return 1

    print(rendered)
    _write_output(workspace.outputs_dir / f"{project}_prompt_latest.md", rendered)
    return 0


def handoff(workspace: Workspace, project: str) -> int:
    workspace.ensure_outputs_dir()
    sections, code = _load_project_context(workspace, project)
    if code != 0:
        return code

    sections_map = {name: text for name, text in sections}
    cleaned_sections = {name: _strip_leading_h1(text) for name, text in sections_map.items()}

    rendered, code = _render_template(
        workspace,
        "handoff.md",
        {
            "project_name": project,
            "project_background": cleaned_sections.get("project.md", ""),
            "development_environment": cleaned_sections.get("environment.md", ""),
            "current_progress": cleaned_sections.get("current_status.md", ""),
            "technical_decisions": cleaned_sections.get("decisions.md", ""),
            "current_problems": cleaned_sections.get("problems.md", ""),
            "common_commands": cleaned_sections.get("commands.md", ""),
            "next_tasks": cleaned_sections.get("todo.md", ""),
            "ai_collab_rules": cleaned_sections.get("ai_rules.md", ""),
            "suggested_work": (
                "先阅读项目上下文，优先在现有 OpenCV + YOLO + ROS2 流程上做局部优化，"
                "不要重复询问上下文已明确的信息，修改后说明变更原因和验证方式。"
            ),
            "context": _context_block([(name, cleaned_sections.get(name, text)) for name, text in sections]),
        },
    )
    if code != 0 or rendered is None:
        return 1

    print(rendered)
    _write_output(workspace.outputs_dir / f"{project}_handoff.md", rendered)
    return 0


def backends(workspace: Workspace) -> int:
    workspace.ensure_outputs_dir()
    config_path = workspace.config_path
    if not config_path.exists():
        return _error("未找到 config.yaml，请先创建配置文件。")

    config = _load_yaml(config_path)
    backends_value = config.get("ai_backends", [])
    print("后端配置")
    if not backends_value:
        print("当前没有配置后端。")
        return 0
    if not isinstance(backends_value, list):
        return _error("config.yaml 中的 ai_backends 必须是列表。")

    for backend in backends_value:
        if not isinstance(backend, dict):
            return _error("config.yaml 中的 ai_backends 每一项必须是映射。")

        name = str(backend.get("name", "")).strip() or "(unnamed)"
        backend_type = str(backend.get("type", "")).strip()
        print(f"- 名称: {name}")
        print(f"  类型: {backend_type}")

        if backend_type == "cli":
            print(f"  命令: {backend.get('command', '')}")
        elif backend_type == "api":
            print(f"  提供方: {backend.get('provider', '')}")
            print(f"  基础地址: {backend.get('base_url', '')}")
            print(f"  模型: {backend.get('model', '')}")
            print(f"  api_key_env: {backend.get('api_key_env', '')}")
        elif backend_type == "manual":
            print(f"  目标: {backend.get('target', '')}")
        else:
            print(f"  未支持类型: {backend_type}")
        print()

    return 0
