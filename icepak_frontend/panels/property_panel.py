from __future__ import annotations

from PySide6.QtWidgets import QDockWidget, QTableWidget, QTableWidgetItem

from ..models import PropertyItem


class PropertyDock(QDockWidget):
    def __init__(self, parent=None) -> None:
        super().__init__("Properties", parent)
        self.table = QTableWidget(self)
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(("Category", "Property", "Value"))
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setObjectName("propertySurface")
        self.setWidget(self.table)

    def set_properties(self, items: tuple[PropertyItem, ...]) -> None:
        self.table.setRowCount(len(items))
        for index, item in enumerate(items):
            self.table.setItem(index, 0, QTableWidgetItem(item.category))
            self.table.setItem(index, 1, QTableWidgetItem(item.name))
            self.table.setItem(index, 2, QTableWidgetItem(item.value))
        self.table.resizeColumnsToContents()