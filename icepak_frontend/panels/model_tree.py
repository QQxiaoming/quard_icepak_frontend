from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDockWidget, QTreeWidget, QTreeWidgetItem

from ..models import ProjectNode


class ModelTreeDock(QDockWidget):
    nodeSelected = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__("Model Tree", parent)
        self.tree = QTreeWidget(self)
        self.tree.setHeaderLabels(("Name", "Kind", "Detail"))
        self.tree.itemSelectionChanged.connect(self._emit_selection)
        self.setWidget(self.tree)

    def set_nodes(self, nodes: tuple[ProjectNode, ...], selected_node_id: str = "") -> None:
        self.tree.clear()
        for node in nodes:
            item = self._create_item(node)
            self.tree.addTopLevelItem(item)
            item.setExpanded(True)
        self.tree.resizeColumnToContents(0)
        self.tree.resizeColumnToContents(1)
        if selected_node_id:
            matching_item = self._find_item_by_node_id(selected_node_id)
            if matching_item is not None:
                matching_item.setSelected(True)
                self.tree.setCurrentItem(matching_item)

    def _create_item(self, node: ProjectNode) -> QTreeWidgetItem:
        item = QTreeWidgetItem((node.name, node.kind, node.detail))
        item.setData(0, Qt.UserRole, node.node_id)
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

    def _find_item_by_node_id(self, node_id: str) -> QTreeWidgetItem | None:
        stack: list[QTreeWidgetItem] = [self.tree.topLevelItem(index) for index in range(self.tree.topLevelItemCount())]
        while stack:
            item = stack.pop()
            if item.data(0, Qt.UserRole) == node_id:
                return item
            for child_index in range(item.childCount()):
                stack.append(item.child(child_index))
        return None