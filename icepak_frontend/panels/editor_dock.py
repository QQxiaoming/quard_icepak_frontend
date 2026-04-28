from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..models import PropertyItem


class EditorDock(QDockWidget):
    resetViewRequested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__("Editor", parent)
        container = QWidget(self)
        container.setObjectName("propertySurface")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.tabs = QTabWidget(container)

        overview_tab = QWidget(container)
        overview_layout = QVBoxLayout(overview_tab)
        overview_layout.setContentsMargins(0, 0, 0, 0)
        overview_layout.setSpacing(8)
        self.object_name_label = QLabel("Object: -", overview_tab)
        self.object_type_label = QLabel("Type: -", overview_tab)
        self.object_kind_label = QLabel("Kind: -", overview_tab)
        self.object_bounds_label = QLabel("Bounds: -", overview_tab)
        self.scene_status_label = QLabel("Scene: no active selection", overview_tab)
        for label in (
            self.object_name_label,
            self.object_type_label,
            self.object_kind_label,
            self.object_bounds_label,
            self.scene_status_label,
        ):
            label.setWordWrap(True)
            label.setObjectName("sectionCaption")
            overview_layout.addWidget(label)
        overview_layout.addStretch(1)

        properties_tab = QWidget(container)
        properties_layout = QVBoxLayout(properties_tab)
        properties_layout.setContentsMargins(0, 0, 0, 0)
        properties_layout.setSpacing(8)
        self.table = QTableWidget(properties_tab)
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(("Category", "Property", "Value"))
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        properties_layout.addWidget(self.table)

        display_tab = QWidget(container)
        display_layout = QVBoxLayout(display_tab)
        display_layout.setContentsMargins(0, 0, 0, 0)
        display_layout.setSpacing(10)
        controls_row = QHBoxLayout()
        controls_row.setSpacing(8)
        self.reset_view_button = QPushButton("Reset View", display_tab)
        self.reset_view_button.clicked.connect(self.resetViewRequested.emit)
        controls_row.addWidget(self.reset_view_button)
        controls_row.addStretch(1)
        self.display_hint_label = QLabel(
            "Viewport supports pan, rotate, zoom, and selection highlighting. More display toggles can be added here.",
            display_tab,
        )
        self.display_hint_label.setWordWrap(True)
        self.display_hint_label.setObjectName("sectionCaption")
        display_layout.addLayout(controls_row)
        display_layout.addWidget(self.display_hint_label)
        display_layout.addStretch(1)

        self.tabs.addTab(overview_tab, "Overview")
        self.tabs.addTab(properties_tab, "Properties")
        self.tabs.addTab(display_tab, "Display")
        layout.addWidget(self.tabs)
        self.setWidget(container)

    def set_properties(self, items: tuple[PropertyItem, ...]) -> None:
        self.table.setRowCount(len(items))
        for index, item in enumerate(items):
            self.table.setItem(index, 0, QTableWidgetItem(item.category))
            self.table.setItem(index, 1, QTableWidgetItem(item.name))
            self.table.setItem(index, 2, QTableWidgetItem(item.value))
        self.table.resizeColumnsToContents()

    def set_selection_context(
        self,
        *,
        node_details: dict[str, str] | None,
        render_count: int,
        render_unit: str,
    ) -> None:
        if not node_details:
            self.object_name_label.setText("Object: -")
            self.object_type_label.setText("Type: -")
            self.object_kind_label.setText("Kind: -")
            self.object_bounds_label.setText("Bounds: -")
            self.scene_status_label.setText(f"Scene: {render_count} render blocks")
            return

        unit_suffix = f" {render_unit}" if render_unit else ""
        bounds = "-"
        if all(node_details.get(key, "") for key in ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")):
            bounds = (
                f"X {node_details.get('xmin')}..{node_details.get('xmax')}{unit_suffix} | "
                f"Y {node_details.get('ymin')}..{node_details.get('ymax')}{unit_suffix} | "
                f"Z {node_details.get('zmin')}..{node_details.get('zmax')}{unit_suffix}"
            )
        self.object_name_label.setText(f"Object: {node_details.get('object_name', '-')}")
        self.object_type_label.setText(f"Type: {node_details.get('object_type', '-')}")
        self.object_kind_label.setText(f"Kind: {node_details.get('node_kind', '-')}")
        self.object_bounds_label.setText(f"Bounds: {bounds}")
        self.scene_status_label.setText(f"Scene: {render_count} render blocks | unit {render_unit or '-'}")