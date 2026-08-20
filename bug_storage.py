"""Хранение баг-репортов в JSON-файле."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

SEVERITIES = ("Low", "Medium", "High", "Critical")
STATUSES = ("Open", "In Progress", "Fixed", "Closed")

EDITABLE_FIELDS = (
    "title",
    "description",
    "steps",
    "expected_result",
    "actual_result",
    "severity",
    "status",
)


class BugStorage:
    """Простое хранилище баг-репортов."""

    def __init__(self, filename: str = "bugs.json") -> None:
        self.path = Path(filename)
        self.bugs: list[dict] = []
        self.load()

    def load(self) -> None:
        """Загружает баги из файла, если он существует."""
        if not self.path.exists():
            self.bugs = []
            return

        try:
            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)
            self.bugs = data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            self.bugs = []

    def save(self) -> None:
        """Записывает все баги в файл."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            json.dump(self.bugs, file, ensure_ascii=False, indent=2)

    def get_all(self) -> list[dict]:
        """Возвращает список багов: сначала новые."""
        return sorted(self.bugs, key=lambda bug: bug["id"], reverse=True)

    def get_by_id(self, bug_id: int) -> dict | None:
        """Находит баг по номеру."""
        for bug in self.bugs:
            if bug["id"] == bug_id:
                return bug
        return None

    def create(self, data: dict) -> dict:
        """Создаёт новый баг-репорт."""
        title = str(data.get("title", "")).strip()
        if not title:
            raise ValueError("Название ошибки не может быть пустым")

        severity = str(data.get("severity", "Medium"))
        if severity not in SEVERITIES:
            raise ValueError(f"Неизвестная серьёзность: {severity}")

        status = str(data.get("status", "Open"))
        if status not in STATUSES:
            raise ValueError(f"Неизвестный статус: {status}")

        bug = {
            "id": self._next_id(),
            "title": title,
            "description": str(data.get("description", "")).strip(),
            "steps": str(data.get("steps", "")).strip(),
            "expected_result": str(data.get("expected_result", "")).strip(),
            "actual_result": str(data.get("actual_result", "")).strip(),
            "severity": severity,
            "status": status,
            "created_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
        }
        self.bugs.append(bug)
        self.save()
        return bug

    def update(self, bug_id: int, data: dict) -> dict:
        """Обновляет поля баг-репорта."""
        bug = self.get_by_id(bug_id)
        if bug is None:
            raise KeyError(f"Баг с номером {bug_id} не найден")

        if "title" in data and not str(data["title"]).strip():
            raise ValueError("Название ошибки не может быть пустым")

        if "severity" in data and data["severity"] not in SEVERITIES:
            raise ValueError(f"Неизвестная серьёзность: {data['severity']}")

        if "status" in data and data["status"] not in STATUSES:
            raise ValueError(f"Неизвестный статус: {data['status']}")

        for field in EDITABLE_FIELDS:
            if field in data:
                bug[field] = str(data[field]).strip()

        self.save()
        return bug

    def delete(self, bug_id: int) -> None:
        """Удаляет баг-репорт."""
        bug = self.get_by_id(bug_id)
        if bug is None:
            raise KeyError(f"Баг с номером {bug_id} не найден")

        self.bugs.remove(bug)
        self.save()

    def count_by_status(self) -> dict[str, int]:
        """Считает количество багов в каждом статусе."""
        return {status: sum(1 for bug in self.bugs if bug["status"] == status) for status in STATUSES}

    def _next_id(self) -> int:
        return max((bug["id"] for bug in self.bugs), default=0) + 1
