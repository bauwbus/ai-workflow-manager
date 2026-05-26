from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .backend_manager import run_backend, run_codex_backend
from .commands import backends as backends_cmd
from .commands import context as context_cmd
from .commands import handoff as handoff_cmd
from .commands import list_projects as list_cmd
from .commands import prompt as prompt_cmd
from .core import Workspace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="main.py")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list")

    context_parser = subparsers.add_parser("context")
    context_parser.add_argument("project")

    prompt_parser = subparsers.add_parser("prompt")
    prompt_parser.add_argument("project")
    prompt_parser.add_argument("--target", required=True)
    prompt_parser.add_argument("--task", required=True)

    handoff_parser = subparsers.add_parser("handoff")
    handoff_parser.add_argument("project")

    ask_parser = subparsers.add_parser("ask")
    ask_parser.add_argument("project")
    ask_parser.add_argument("--backend")
    ask_parser.add_argument("--task", required=True)

    codex_parser = subparsers.add_parser("codex")
    codex_parser.add_argument("project")
    codex_parser.add_argument("--backend")
    codex_parser.add_argument("--task", required=True)
    codex_parser.add_argument("--execute", action="store_true")

    subparsers.add_parser("backends")
    return parser


def run(argv: list[str] | None = None, root: Path | None = None) -> int:
    args = build_parser().parse_args(argv)
    workspace = Workspace(root or Path.cwd())

    if args.command == "list":
        return list_cmd(workspace)
    if args.command == "context":
        return context_cmd(workspace, args.project)
    if args.command == "prompt":
        return prompt_cmd(workspace, args.project, args.target, args.task)
    if args.command == "handoff":
        return handoff_cmd(workspace, args.project)
    if args.command == "ask":
        return run_backend(workspace, args.project, args.backend, args.task)
    if args.command == "codex":
        return run_codex_backend(workspace, args.project, args.backend, args.task, execute=args.execute)
    if args.command == "backends":
        return backends_cmd(workspace)
    raise ValueError(f"Unsupported command: {args.command}")


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
