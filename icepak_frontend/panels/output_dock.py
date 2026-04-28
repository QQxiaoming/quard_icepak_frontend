from __future__ import annotations

from PySide6.QtWidgets import QDockWidget, QListWidget, QListWidgetItem, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget

from ..models import BackendCommand, BackendJob


class OutputDock(QDockWidget):
    def __init__(self, parent=None) -> None:
        super().__init__("Output", parent)
        container = QWidget(self)
        container.setObjectName("taskSurface")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.tabs = QTabWidget(container)
        self.log_console = QPlainTextEdit(container)
        self.log_console.setReadOnly(True)
        self.log_console.setPlaceholderText("Runtime logs will appear here.")

        self.job_list = QListWidget(container)
        self.command_preview = QPlainTextEdit(container)
        self.command_preview.setReadOnly(True)
        self.command_preview.setPlaceholderText("Last command preview will appear here.")

        self.tabs.addTab(self.log_console, "Console")
        self.tabs.addTab(self.job_list, "Tasks")
        self.tabs.addTab(self.command_preview, "Command")
        layout.addWidget(self.tabs)
        self.setWidget(container)

    def set_logs(self, messages: list[str]) -> None:
        self.log_console.setPlainText("\n".join(messages))
        self.log_console.verticalScrollBar().setValue(self.log_console.verticalScrollBar().maximum())

    def set_jobs(self, jobs: list[BackendJob]) -> None:
        self.job_list.clear()
        for job in jobs:
            self.job_list.addItem(QListWidgetItem(f"[{job.status}] {job.title} - {job.detail}"))
        last_command = next((job.command for job in jobs if job.command is not None), None)
        self.set_last_command(last_command)

    def set_last_command(self, command: BackendCommand | None) -> None:
        self.command_preview.setPlainText(command.preview_text() if command is not None else "")