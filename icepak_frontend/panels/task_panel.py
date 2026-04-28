from __future__ import annotations

from PySide6.QtWidgets import QDockWidget, QLabel, QListWidget, QListWidgetItem, QPlainTextEdit, QVBoxLayout, QWidget

from ..models import BackendJob


class TaskDock(QDockWidget):
    def __init__(self, parent=None) -> None:
        super().__init__("Tasks", parent)
        container = QWidget(self)
        container.setObjectName("taskSurface")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.summary = QLabel("No backend tasks yet.", container)
        self.summary.setObjectName("sectionCaption")
        self.job_list = QListWidget(container)
        self.command_preview = QPlainTextEdit(container)
        self.command_preview.setReadOnly(True)
        self.command_preview.setPlaceholderText("Command preview will appear here.")

        layout.addWidget(self.summary)
        layout.addWidget(self.job_list, 1)
        layout.addWidget(self.command_preview, 1)
        self.setWidget(container)

    def set_jobs(self, jobs: list[BackendJob]) -> None:
        self.job_list.clear()
        self.summary.setText(f"{len(jobs)} backend tasks available.")
        preview_parts: list[str] = []
        for job in jobs:
            item = QListWidgetItem(f"[{job.status}] {job.title} - {job.detail}")
            self.job_list.addItem(item)
            if job.command is not None:
                preview_parts.append(f"[{job.title}]\n{job.command.preview_text()}")
        self.command_preview.setPlainText("\n\n".join(preview_parts))