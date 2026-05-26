from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


PROJECT_FILES = [
    "project.md",
    "environment.md",
    "current_status.md",
    "decisions.md",
    "problems.md",
    "commands.md",
    "todo.md",
    "ai_rules.md",
]


@dataclass(frozen=True)
class Workspace:
    root: Path

    @property
    def projects_dir(self) -> Path:
        return self.root / "projects"

    @property
    def templates_dir(self) -> Path:
        return self.root / "templates"

    @property
    def outputs_dir(self) -> Path:
        return self.root / "outputs"

    @property
    def config_path(self) -> Path:
        return self.root / "config.yaml"

    def ensure_outputs_dir(self) -> None:
        self.outputs_dir.mkdir(parents=True, exist_ok=True)

