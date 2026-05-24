import json
import os
import time
from dataclasses import dataclass, asdict, field
from pathlib import Path


@dataclass
class Project:
    name: str
    folder_path: str
    output_path: str = ""
    last_opened: float = field(default_factory=time.time)


class ProjectManager:
    def __init__(self):
        self.config_dir = Path.home() / ".excel2json"
        self.projects_file = self.config_dir / "projects.json"
        self.config_dir.mkdir(parents=True, exist_ok=True)

    def load_projects(self) -> list[Project]:
        if not self.projects_file.exists():
            return []
        try:
            with open(self.projects_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [Project(**item) for item in data]
        except (json.JSONDecodeError, TypeError):
            return []

    def save_projects(self, projects: list[Project]):
        data = [asdict(p) for p in projects]
        with open(self.projects_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def add_project(self, project: Project):
        projects = self.load_projects()
        existing = next(
            (p for p in projects if p.folder_path == project.folder_path), None
        )
        if existing:
            existing.name = project.name
            existing.output_path = project.output_path
            existing.last_opened = project.last_opened
        else:
            projects.append(project)
        self.save_projects(projects)

    def remove_project(self, folder_path: str):
        projects = self.load_projects()
        projects = [p for p in projects if p.folder_path != folder_path]
        self.save_projects(projects)

    def touch_project(self, folder_path: str):
        projects = self.load_projects()
        for p in projects:
            if p.folder_path == folder_path:
                p.last_opened = time.time()
                self.save_projects(projects)
                return

    def get_recent_projects(self, n: int = 8) -> list[Project]:
        projects = self.load_projects()
        projects.sort(key=lambda p: p.last_opened, reverse=True)
        return projects[:n]
