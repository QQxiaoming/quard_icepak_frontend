from __future__ import annotations

from PySide6.QtGui import QAction, QIcon
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import (
    QComboBox,
    QDockWidget,
    QLabel,
    QLineEdit,
    QMenu,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import ProjectNode


class BrowserDock(QDockWidget):
    nodeSelected = Signal(str)
    focusRequested = Signal(str)
    hideRequested = Signal(str)
    isolateRequested = Signal(str)
    showAllRequested = Signal()
    zoomRequested = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__("Browser", parent)
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        self.tabs = QTabWidget(container)

        model_tab = QWidget(container)
        model_layout = QVBoxLayout(model_tab)
        model_layout.setContentsMargins(0, 0, 0, 0)
        model_layout.setSpacing(8)
        self.search_edit = QLineEdit(model_tab)
        self.search_edit.setPlaceholderText("Filter model tree")
        self.type_filter_combo = QComboBox(model_tab)
        self.type_filter_combo.currentIndexChanged.connect(self._apply_filter)
        self.summary_label = QLabel("No project loaded.", model_tab)
        self.summary_label.setObjectName("sectionCaption")
        self.tree = QTreeWidget(model_tab)
        self.tree.setHeaderLabels(("Name", "Kind", "Detail"))
        self.tree.itemSelectionChanged.connect(self._emit_selection)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        self.search_edit.textChanged.connect(self._apply_filter)
        model_layout.addWidget(self.search_edit)
        model_layout.addWidget(self.type_filter_combo)
        model_layout.addWidget(self.summary_label)
        model_layout.addWidget(self.tree, 1)

        project_tab = QWidget(container)
        project_layout = QVBoxLayout(project_tab)
        project_layout.setContentsMargins(0, 0, 0, 0)
        project_layout.setSpacing(8)
        self.project_name_label = QLabel("Project: not connected", project_tab)
        self.project_path_label = QLabel("Path: -", project_tab)
        self.project_path_label.setWordWrap(True)
        self.scene_summary_label = QLabel("Scene: no renderable objects", project_tab)
        self.scene_summary_label.setWordWrap(True)
        self.runtime_summary_label = QLabel("Runtime: pending configuration", project_tab)
        self.runtime_summary_label.setWordWrap(True)
        for widget in (
            self.project_name_label,
            self.project_path_label,
            self.scene_summary_label,
            self.runtime_summary_label,
        ):
            widget.setObjectName("sectionCaption")
            project_layout.addWidget(widget)
        project_layout.addStretch(1)

        self.tabs.addTab(model_tab, "Model")
        self.tabs.addTab(project_tab, "Project")
        layout.addWidget(self.tabs)
        self.setWidget(container)
        self._refresh_type_filter_options(())

    def set_nodes(self, nodes: tuple[ProjectNode, ...], selected_node_id: str = "") -> None:
        self.tree.clear()
        self._refresh_type_filter_options(nodes)
        for node in nodes:
            item = self._create_item(node)
            self.tree.addTopLevelItem(item)
            item.setExpanded(True)
        self.tree.resizeColumnToContents(0)
        self.tree.resizeColumnToContents(1)
        self._apply_filter(self.search_edit.text())
        if selected_node_id:
            matching_item = self._find_item_by_node_id(selected_node_id)
            if matching_item is not None:
                self.tree.setCurrentItem(matching_item)
                matching_item.setSelected(True)

    def set_project_context(
        self,
        *,
        project_name: str,
        project_path: str,
        runtime_text: str,
        node_count: int,
        render_count: int,
        render_unit: str,
    ) -> None:
        self.project_name_label.setText(f"Project: {project_name or 'not connected'}")
        self.project_path_label.setText(f"Path: {project_path or '-'}")
        unit_suffix = f" ({render_unit})" if render_unit else ""
        self.scene_summary_label.setText(f"Scene: {render_count} renderable blocks{unit_suffix} | {node_count} tree nodes")
        self.runtime_summary_label.setText(f"Runtime: {runtime_text}")
        self.summary_label.setText(f"{node_count} nodes in browser | {render_count} render blocks")

    def _create_item(self, node: ProjectNode) -> QTreeWidgetItem:
        item = QTreeWidgetItem((node.name, node.kind, node.detail))
        item.setData(0, Qt.UserRole, node.node_id)
        searchable = f"{node.name} {node.kind} {node.detail}".casefold()
        item.setData(0, Qt.UserRole + 1, searchable)
        item.setData(0, Qt.UserRole + 2, node.kind)
        item.setIcon(0, self._icon_for_node(node))
        for child in node.children:
            item.addChild(self._create_item(child))
        return item

    def _emit_selection(self) -> None:
        items = self.tree.selectedItems()
        if not items:
            return
        node_id = items[0].data(0, Qt.UserRole)
        if node_id:
            self.nodeSelected.emit(str(node_id))

    def _apply_filter(self, text: str | int) -> None:
        if isinstance(text, int):
            filter_text = self.search_edit.text().strip().casefold()
        else:
            filter_text = text.strip().casefold()
        selected_type = str(self.type_filter_combo.currentData() or "")
        for index in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(index)
            self._apply_filter_to_item(item, filter_text, selected_type)

    def _apply_filter_to_item(self, item: QTreeWidgetItem, filter_text: str, selected_type: str) -> bool:
        item_type = str(item.data(0, Qt.UserRole + 2) or "")
        matches_text = not filter_text or filter_text in str(item.data(0, Qt.UserRole + 1) or "")
        matches_type = not selected_type or item_type == selected_type
        matches_self = matches_text and matches_type
        matches_child = False
        for child_index in range(item.childCount()):
            child = item.child(child_index)
            matches_child = self._apply_filter_to_item(child, filter_text, selected_type) or matches_child
        visible = matches_self or matches_child
        item.setHidden(not visible)
        if visible and filter_text:
            item.setExpanded(True)
        return visible

    def _refresh_type_filter_options(self, nodes: tuple[ProjectNode, ...]) -> None:
        type_names = sorted(self._collect_node_types(nodes))
        current_value = str(self.type_filter_combo.currentData() or "")
        self.type_filter_combo.blockSignals(True)
        self.type_filter_combo.clear()
        self.type_filter_combo.addItem("All types", "")
        for type_name in type_names:
            self.type_filter_combo.addItem(type_name, type_name)
        current_index = self.type_filter_combo.findData(current_value)
        self.type_filter_combo.setCurrentIndex(0 if current_index < 0 else current_index)
        self.type_filter_combo.blockSignals(False)

    def _collect_node_types(self, nodes: tuple[ProjectNode, ...]) -> set[str]:
        values: set[str] = set()
        for node in nodes:
            if node.kind:
                values.add(node.kind)
            values.update(self._collect_node_types(node.children))
        return values

    def _icon_for_node(self, node: ProjectNode) -> QIcon:
        style = self.style()
        kind = (node.kind or "").casefold()
        node_kind = (node.node_kind or "").casefold()
        if node_kind == "shape":
            return style.standardIcon(style.StandardPixmap.SP_FileIcon)
        if kind in {"block", "pcb", "solid"}:
            return style.standardIcon(style.StandardPixmap.SP_DriveHDIcon)
        if kind in {"fan", "blower"}:
            return style.standardIcon(style.StandardPixmap.SP_BrowserReload)
        if kind in {"assembly", "group"}:
            return style.standardIcon(style.StandardPixmap.SP_DirIcon)
        if kind in {"domain", "region"}:
            return style.standardIcon(style.StandardPixmap.SP_DriveNetIcon)
        return style.standardIcon(style.StandardPixmap.SP_DirOpenIcon)

    def _show_context_menu(self, position) -> None:
        item = self.tree.itemAt(position)
        if item is None:
            return
        node_id = str(item.data(0, Qt.UserRole) or "")
        if not node_id:
            return

        menu = QMenu(self)
        focus_action = QAction("Focus in Viewport", self)
        focus_action.triggered.connect(lambda: self.focusRequested.emit(node_id))
        hide_action = QAction("Hide", self)
        hide_action.triggered.connect(lambda: self.hideRequested.emit(node_id))
        isolate_action = QAction("Isolate", self)
        isolate_action.triggered.connect(lambda: self.isolateRequested.emit(node_id))
        show_all_action = QAction("Show All", self)
        show_all_action.triggered.connect(self.showAllRequested.emit)
        zoom_action = QAction("Zoom to Selection", self)
        zoom_action.triggered.connect(lambda: self.zoomRequested.emit(node_id))
        expand_action = QAction("Expand Branch", self)
        expand_action.triggered.connect(lambda: self._expand_branch(item, True))
        collapse_action = QAction("Collapse Branch", self)
        collapse_action.triggered.connect(lambda: self._expand_branch(item, False))
        copy_name_action = QAction("Copy Object Name", self)
        copy_name_action.triggered.connect(lambda: QApplication.clipboard().setText(item.text(0)))

        menu.addAction(focus_action)
        menu.addAction(zoom_action)
        menu.addSeparator()
        menu.addAction(hide_action)
        menu.addAction(isolate_action)
        menu.addAction(show_all_action)
        menu.addSeparator()
        menu.addAction(expand_action)
        menu.addAction(collapse_action)
        menu.addSeparator()
        menu.addAction(copy_name_action)
        menu.exec(self.tree.viewport().mapToGlobal(position))

    def _expand_branch(self, item: QTreeWidgetItem, expanded: bool) -> None:
        item.setExpanded(expanded)
        for child_index in range(item.childCount()):
            self._expand_branch(item.child(child_index), expanded)

    def _find_item_by_node_id(self, node_id: str) -> QTreeWidgetItem | None:
        stack: list[QTreeWidgetItem] = [self.tree.topLevelItem(index) for index in range(self.tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            if item.data(0, Qt.UserRole) == node_id:
                return item
            for child_index in range(item.childCount()):
                stack.append(item.child(child_index))
        return None