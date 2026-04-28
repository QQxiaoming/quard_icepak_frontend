from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from .shell import IcepakWorkbenchWindow
from .theme import apply_workbench_palette


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Icepak Frontend Workbench")
    app.setOrganizationName("QQxiaoming")
    apply_workbench_palette(app)

    window = IcepakWorkbenchWindow()
    window.show()
    return app.exec()