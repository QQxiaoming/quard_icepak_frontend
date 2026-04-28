from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QBrush, QMouseEvent, QPainter, QPen, QPolygonF, QWheelEvent
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from ..models import RenderBlock


class ViewportPanel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("viewportSurface")
        self.records: tuple[RenderBlock, ...] = ()
        self.selected_node_id: str | None = None
        self.render_unit = ""
        self.yaw_degrees = 45.0
        self.pitch_degrees = 30.0
        self.zoom_factor = 0.9
        self.pan_offset_x = 0.0
        self.pan_offset_y = 0.0
        self.hidden_node_ids: set[str] = set()
        self.isolated_node_ids: set[str] | None = None
        self._last_mouse_position: QPoint | None = None
        self._drag_mode: str | None = None
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        self.title = QLabel("Workbench Viewport", self)
        self.title.setObjectName("heroTitle")
        self.subtitle = QLabel(
            "这里预留给几何视图、网格叠加、选区高亮和结果层。当前版本只提供工作台表面和视觉锚点。",
            self,
        )
        self.subtitle.setWordWrap(True)
        self.subtitle.setObjectName("heroSubtitle")
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)
        layout.addStretch(1)

    def set_scene(self, records: tuple[RenderBlock, ...], selected_node_id: str = "", render_unit: str = "") -> None:
        self.records = records
        self.selected_node_id = selected_node_id or None
        self.render_unit = render_unit
        valid_node_ids = {record.node_id for record in records}
        self.hidden_node_ids.intersection_update(valid_node_ids)
        if self.isolated_node_ids is not None:
            self.isolated_node_ids.intersection_update(valid_node_ids)
            if not self.isolated_node_ids:
                self.isolated_node_ids = None
        self.update()

    def reset_view(self) -> None:
        self.yaw_degrees = 45.0
        self.pitch_degrees = 30.0
        self.zoom_factor = 0.9
        self.pan_offset_x = 0.0
        self.pan_offset_y = 0.0
        self._last_mouse_position = None
        self._drag_mode = None
        self.update()

    def hide_nodes(self, node_ids: set[str]) -> None:
        self.hidden_node_ids.update(node_ids)
        if self.isolated_node_ids is not None:
            self.isolated_node_ids.difference_update(node_ids)
            if not self.isolated_node_ids:
                self.isolated_node_ids = None
        self.update()

    def isolate_nodes(self, node_ids: set[str]) -> None:
        self.isolated_node_ids = set(node_ids)
        self.hidden_node_ids.clear()
        self.update()

    def show_all_nodes(self) -> None:
        self.hidden_node_ids.clear()
        self.isolated_node_ids = None
        self.update()

    def zoom_to_nodes(self, node_ids: set[str]) -> None:
        target_records = tuple(record for record in self._visible_records() if record.node_id in node_ids)
        if not target_records:
            target_records = tuple(record for record in self.records if record.node_id in node_ids)
        if not target_records:
            return
        self._fit_records(target_records)
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if not self.records:
            rect = self.rect().adjusted(32, 110, -32, -32)
            painter.setPen(QPen(QColor("#b6ab96"), 1, Qt.DashLine))
            painter.drawRoundedRect(rect, 18, 18)
            painter.setPen(QColor("#48606e"))
            painter.drawText(rect, Qt.AlignCenter, "同步模型树后将在这里显示 block 3D 包围盒")
            return

        visible_records = self._visible_records()
        if not visible_records:
            rect = self.rect().adjusted(32, 110, -32, -32)
            painter.setPen(QPen(QColor("#b6ab96"), 1, Qt.DashLine))
            painter.drawRoundedRect(rect, 18, 18)
            painter.setPen(QColor("#48606e"))
            painter.drawText(rect, Qt.AlignCenter, "当前过滤条件下没有可见对象")
            return

        projected_blocks: list[tuple[RenderBlock, list[tuple[QPointF, float]]]] = []
        all_points: list[QPointF] = []
        for record in visible_records:
            points_3d = self._build_box_points(record)
            projected = [self._project_point(*point) for point in points_3d]
            projected_blocks.append((record, projected))
            all_points.extend(point for point, _depth in projected)

        if not all_points:
            return

        min_x = min(point.x() for point in all_points)
        max_x = max(point.x() for point in all_points)
        min_y = min(point.y() for point in all_points)
        max_y = max(point.y() for point in all_points)
        span_x = max(max_x - min_x, 1.0)
        span_y = max(max_y - min_y, 1.0)

        viewport = QRectF(self.rect()).adjusted(18.0, 110.0, -18.0, -18.0)
        scale = min(viewport.width() / span_x, viewport.height() / span_y) * self.zoom_factor
        offset_x = viewport.center().x() - ((min_x + max_x) / 2.0) * scale + self.pan_offset_x
        offset_y = viewport.center().y() - ((min_y + max_y) / 2.0) * scale + self.pan_offset_y

        def map_point(point: QPointF) -> QPointF:
            return QPointF(point.x() * scale + offset_x, point.y() * scale + offset_y)

        projected_blocks.sort(key=lambda item: sum(depth for _point, depth in item[1]) / max(len(item[1]), 1))
        for record, projected in projected_blocks:
            mapped_points = [map_point(point) for point, _depth in projected]
            is_selected = record.node_id == self.selected_node_id
            self._draw_faces(painter, mapped_points, projected, is_selected)
            painter.setPen(QPen(QColor("#0b6e69") if is_selected else QColor("#8ca0aa"), 2.4 if is_selected else 1.0))
            for start_index, end_index in self._box_edges():
                painter.drawLine(mapped_points[start_index], mapped_points[end_index])

        self._draw_axis_marker(painter)
        self._draw_legend(painter)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._button_value(event.button()) == self._button_value(self._right_button_flag()):
            self._last_mouse_position = event.position().toPoint()
            self._drag_mode = "rotate"
            self.grabMouse()
            event.accept()
            return
        if self._button_value(event.button()) == self._button_value(self._left_button_flag()):
            self._last_mouse_position = event.position().toPoint()
            self._drag_mode = "pan"
            self.grabMouse()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._last_mouse_position is None or self._drag_mode is None:
            super().mouseMoveEvent(event)
            return
        current_position = event.position().toPoint()
        delta = current_position - self._last_mouse_position
        self._last_mouse_position = current_position
        if self._drag_mode == "rotate":
            self.yaw_degrees += delta.x() * 0.6
            self.pitch_degrees = max(-89.0, min(89.0, self.pitch_degrees - delta.y() * 0.4))
        else:
            self.pan_offset_x += delta.x()
            self.pan_offset_y += delta.y()
        self.update()
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag_mode is not None:
            self._last_mouse_position = None
            self._drag_mode = None
            self.releaseMouse()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta_steps = event.angleDelta().y() / 120.0
        if delta_steps == 0:
            super().wheelEvent(event)
            return
        self.zoom_factor = max(0.2, min(12.0, self.zoom_factor * (1.12 ** delta_steps)))
        self.update()
        event.accept()

    def _left_button_flag(self):
        return getattr(Qt, "LeftButton", Qt.MouseButton.LeftButton)

    def _right_button_flag(self):
        return getattr(Qt, "RightButton", Qt.MouseButton.RightButton)

    def _button_value(self, button) -> int:
        try:
            return int(button)
        except TypeError:
            return int(button.value)

    def _build_box_points(self, record: RenderBlock) -> tuple[tuple[float, float, float], ...]:
        return (
            (record.xmin, record.ymin, record.zmin),
            (record.xmax, record.ymin, record.zmin),
            (record.xmax, record.ymax, record.zmin),
            (record.xmin, record.ymax, record.zmin),
            (record.xmin, record.ymin, record.zmax),
            (record.xmax, record.ymin, record.zmax),
            (record.xmax, record.ymax, record.zmax),
            (record.xmin, record.ymax, record.zmax),
        )

    def _box_edges(self) -> tuple[tuple[int, int], ...]:
        return ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7))

    def _box_faces(self) -> tuple[tuple[int, int, int, int], ...]:
        return ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))

    def _draw_faces(self, painter: QPainter, mapped_points: list[QPointF], projected: list[tuple[QPointF, float]], is_selected: bool) -> None:
        fill_color = QColor("#0b6e69" if is_selected else "#cfd8dc")
        fill_color.setAlpha(70 if is_selected else 28)
        face_order = []
        for face in self._box_faces():
            face_depth = sum(projected[index][1] for index in face) / len(face)
            area = self._polygon_signed_area([mapped_points[index] for index in face])
            if abs(area) <= 1.0e-6:
                continue
            face_order.append((face_depth, face, area))
        if not face_order:
            return
        visible_area_sign = 1.0 if max(face_order, key=lambda item: item[0])[2] > 0 else -1.0
        visible_faces = [(face_depth, face) for face_depth, face, area in face_order if area * visible_area_sign > 0]
        visible_faces.sort()
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(fill_color))
        for _depth, face in visible_faces:
            painter.drawPolygon(QPolygonF([mapped_points[index] for index in face]))
        painter.restore()

    def _polygon_signed_area(self, points: list[QPointF]) -> float:
        area = 0.0
        for index, point in enumerate(points):
            next_point = points[(index + 1) % len(points)]
            area += point.x() * next_point.y() - next_point.x() * point.y()
        return area * 0.5

    def _project_point(self, x: float, y: float, z: float) -> tuple[QPointF, float]:
        yaw = math.radians(self.yaw_degrees)
        pitch = math.radians(self.pitch_degrees)
        x1 = x * math.cos(yaw) - y * math.sin(yaw)
        y1 = x * math.sin(yaw) + y * math.cos(yaw)
        z1 = z
        y2 = y1 * math.cos(pitch) - z1 * math.sin(pitch)
        z2 = y1 * math.sin(pitch) + z1 * math.cos(pitch)
        return QPointF(x1, -y2), z2

    def _project_direction(self, x: float, y: float, z: float) -> QPointF:
        projected, _depth = self._project_point(x, y, z)
        length = math.hypot(projected.x(), projected.y())
        if length <= 1.0e-9:
            return QPointF(0.0, 0.0)
        return QPointF(projected.x() / length, projected.y() / length)

    def _build_arrowhead(self, start_point: QPointF, end_point: QPointF, arrow_length: float, arrow_width: float) -> QPolygonF:
        dx = end_point.x() - start_point.x()
        dy = end_point.y() - start_point.y()
        length = math.hypot(dx, dy)
        if length <= 1.0e-9:
            return QPolygonF([end_point, end_point, end_point])
        ux = dx / length
        uy = dy / length
        base_x = end_point.x() - ux * arrow_length
        base_y = end_point.y() - uy * arrow_length
        px = -uy
        py = ux
        return QPolygonF([end_point, QPointF(base_x + px * arrow_width, base_y + py * arrow_width), QPointF(base_x - px * arrow_width, base_y - py * arrow_width)])

    def _draw_axis_marker(self, painter: QPainter) -> None:
        origin = QPointF(34.0, self.height() - 34.0)
        axis_length = 26.0
        axis_specs = (
            ("X", QColor("#d32f2f"), self._project_direction(1.0, 0.0, 0.0)),
            ("Y", QColor("#2e7d32"), self._project_direction(0.0, 1.0, 0.0)),
            ("Z", QColor("#0b6e69"), self._project_direction(0.0, 0.0, 1.0)),
        )
        painter.save()
        for label, color, direction in axis_specs:
            end_point = QPointF(origin.x() + direction.x() * axis_length, origin.y() + direction.y() * axis_length)
            painter.setPen(QPen(color, 2.2))
            painter.drawLine(origin, end_point)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.NoPen)
            painter.drawPolygon(self._build_arrowhead(origin, end_point, 6.0, 4.0))
            painter.setPen(QPen(color, 1.0))
            painter.drawText(QRectF(end_point.x() + 3.0, end_point.y() - 8.0, 14.0, 14.0), Qt.AlignLeft | Qt.AlignVCenter, label)
        painter.setBrush(QBrush(QColor("#48606e")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(origin, 2.2, 2.2)
        painter.restore()

    def _draw_legend(self, painter: QPainter) -> None:
        entries = [(QColor("#0b6e69"), "选中 block"), (QColor("#8ca0aa"), "其他 block")]
        x = 18
        y = 118
        for color, label in entries:
            painter.fillRect(x, y, 12, 12, color)
            painter.setPen(QColor("#48606e"))
            painter.drawText(x + 18, y - 1, 120, 16, Qt.AlignLeft | Qt.AlignVCenter, label)
            y += 20
        if self.hidden_node_ids:
            painter.drawText(x, y + 10, 180, 16, Qt.AlignLeft | Qt.AlignVCenter, f"隐藏对象: {len(self.hidden_node_ids)}")
            y += 20
        if self.isolated_node_ids is not None:
            painter.drawText(x, y + 10, 180, 16, Qt.AlignLeft | Qt.AlignVCenter, f"隔离对象: {len(self.isolated_node_ids)}")
            y += 20
        if self.render_unit:
            painter.drawText(x, y + 10, 160, 16, Qt.AlignLeft | Qt.AlignVCenter, f"单位: {self.render_unit}")

    def _visible_records(self) -> tuple[RenderBlock, ...]:
        records = tuple(record for record in self.records if record.node_id not in self.hidden_node_ids)
        if self.isolated_node_ids is not None:
            records = tuple(record for record in records if record.node_id in self.isolated_node_ids)
        return records

    def _fit_records(self, records: tuple[RenderBlock, ...]) -> None:
        visible_points: list[QPointF] = []
        for record in self._visible_records():
            for point_3d in self._build_box_points(record):
                projected_point, _depth = self._project_point(*point_3d)
                visible_points.append(projected_point)
        projected_points: list[QPointF] = []
        for record in records:
            for point_3d in self._build_box_points(record):
                projected_point, _depth = self._project_point(*point_3d)
                projected_points.append(projected_point)
        if not projected_points or not visible_points:
            return
        scene_min_x = min(point.x() for point in visible_points)
        scene_max_x = max(point.x() for point in visible_points)
        scene_min_y = min(point.y() for point in visible_points)
        scene_max_y = max(point.y() for point in visible_points)
        scene_span_x = max(scene_max_x - scene_min_x, 1.0)
        scene_span_y = max(scene_max_y - scene_min_y, 1.0)
        scene_center_x = (scene_min_x + scene_max_x) / 2.0
        scene_center_y = (scene_min_y + scene_max_y) / 2.0
        min_x = min(point.x() for point in projected_points)
        max_x = max(point.x() for point in projected_points)
        min_y = min(point.y() for point in projected_points)
        max_y = max(point.y() for point in projected_points)
        span_x = max(max_x - min_x, 1.0)
        span_y = max(max_y - min_y, 1.0)
        viewport = QRectF(self.rect()).adjusted(18.0, 110.0, -18.0, -18.0)
        if viewport.width() <= 0 or viewport.height() <= 0:
            return
        scene_fit_scale = min(viewport.width() / scene_span_x, viewport.height() / scene_span_y)
        target_fit_scale = min(viewport.width() / span_x, viewport.height() / span_y) * 0.82
        if scene_fit_scale <= 1.0e-6:
            return
        self.zoom_factor = max(0.2, min(12.0, target_fit_scale / scene_fit_scale))
        center_x = (min_x + max_x) / 2.0
        center_y = (min_y + max_y) / 2.0
        scaled_scene_fit = scene_fit_scale * self.zoom_factor
        self.pan_offset_x = (scene_center_x - center_x) * scaled_scene_fit
        self.pan_offset_y = (scene_center_y - center_y) * scaled_scene_fit