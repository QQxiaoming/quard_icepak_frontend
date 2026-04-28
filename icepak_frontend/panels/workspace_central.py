from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import RenderBlock
from .viewport_panel import ViewportPanel


class WorkspaceCentral(QWidget):
    connectRequested = Signal()
    syncRequested = Signal()
    resetViewRequested = Signal()
    meshPreviewRequested = Signal()
    meshApplyRequested = Signal()
    solveValidateRequested = Signal()
    solveRunRequested = Signal()
    resultsRefreshRequested = Signal()
    resultsExportRequested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.command_bar = QWidget(self)
        self.command_bar.setObjectName("commandBar")
        command_layout = QHBoxLayout(self.command_bar)
        command_layout.setContentsMargins(18, 12, 18, 12)
        command_layout.setSpacing(10)

        self.project_title = QLabel("Icepak Frontend Workbench", self.command_bar)
        self.project_title.setObjectName("heroTitle")
        self.backend_chip = QLabel("Runtime pending", self.command_bar)
        self.backend_chip.setObjectName("statusChip")
        self.connect_button = QPushButton("Connect Project", self.command_bar)
        self.connect_button.clicked.connect(self.connectRequested.emit)
        self.connect_button.setObjectName("accentButton")
        self.sync_button = QPushButton("Sync Scene", self.command_bar)
        self.sync_button.clicked.connect(self.syncRequested.emit)
        self.reset_view_button = QPushButton("Reset View", self.command_bar)
        self.reset_view_button.clicked.connect(self.resetViewRequested.emit)

        command_layout.addWidget(self.project_title, 1)
        command_layout.addWidget(self.backend_chip)
        command_layout.addWidget(self.connect_button)
        command_layout.addWidget(self.sync_button)
        command_layout.addWidget(self.reset_view_button)

        self.workspace_tabs = QTabWidget(self)
        self.workspace_tabs.setObjectName("workspaceTabs")

        model_page = QWidget(self)
        model_layout = QHBoxLayout(model_page)
        model_layout.setContentsMargins(16, 16, 16, 16)
        model_layout.setSpacing(12)
        model_splitter = QSplitter(Qt.Horizontal, model_page)

        self.viewport = ViewportPanel(model_page)
        self.viewport_frame = QFrame(model_page)
        self.viewport_frame.setObjectName("panelCard")
        viewport_frame_layout = QVBoxLayout(self.viewport_frame)
        viewport_frame_layout.setContentsMargins(0, 0, 0, 0)
        viewport_frame_layout.addWidget(self.viewport)

        self.scene_summary = QLabel("Scene not loaded.", model_page)
        self.scene_summary.setObjectName("sectionCaption")
        self.scene_summary.setWordWrap(True)
        self.workflow_summary = QLabel(
            "This page is the main scene workspace. The left browser, right editor, and bottom output remain visible while you work here.",
            model_page,
        )
        self.workflow_summary.setWordWrap(True)
        self.workflow_summary.setObjectName("sectionCaption")
        scene_card = QFrame(model_page)
        scene_card.setObjectName("panelCard")
        scene_card_layout = QVBoxLayout(scene_card)
        scene_card_layout.setContentsMargins(14, 14, 14, 14)
        scene_card_layout.setSpacing(10)
        scene_card_layout.addWidget(QLabel("Scene Overview", scene_card))
        scene_card_layout.addWidget(self.scene_summary)
        scene_card_layout.addWidget(self.workflow_summary)
        scene_card_layout.addStretch(1)

        model_splitter.addWidget(self.viewport_frame)
        model_splitter.addWidget(scene_card)
        model_splitter.setStretchFactor(0, 5)
        model_splitter.setStretchFactor(1, 2)
        model_layout.addWidget(model_splitter)

        mesh_page = self._build_mesh_page()
        solve_page = self._build_solve_page()
        results_page = self._build_results_page()

        self.workspace_tabs.addTab(model_page, "Model")
        self.workspace_tabs.addTab(mesh_page, "Mesh")
        self.workspace_tabs.addTab(solve_page, "Solve")
        self.workspace_tabs.addTab(results_page, "Results")

        layout.addWidget(self.command_bar)
        layout.addWidget(self.workspace_tabs, 1)

    def _build_mesh_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        splitter = QSplitter(Qt.Horizontal, page)

        left_card = QFrame(page)
        left_card.setObjectName("panelCard")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(10)
        left_layout.addWidget(QLabel("Mesh Controls", left_card))

        mesh_form = QFormLayout()
        self.mesh_mode_combo = QComboBox(left_card)
        self.mesh_mode_combo.addItems(("Hex dominant", "Tet dominant", "Cartesian"))
        self.mesh_global_x_edit = QLineEdit("5.0", left_card)
        self.mesh_global_y_edit = QLineEdit("5.0", left_card)
        self.mesh_global_z_edit = QLineEdit("5.0", left_card)
        self.mesh_gap_edit = QLineEdit("1.0", left_card)
        self.mesh_prism_check = QCheckBox("Enable prism layers", left_card)
        self.mesh_prism_check.setChecked(True)
        mesh_form.addRow("Mesher", self.mesh_mode_combo)
        mesh_form.addRow("Global size X", self.mesh_global_x_edit)
        mesh_form.addRow("Global size Y", self.mesh_global_y_edit)
        mesh_form.addRow("Global size Z", self.mesh_global_z_edit)
        mesh_form.addRow("Gap control", self.mesh_gap_edit)
        mesh_form.addRow("Prism", self.mesh_prism_check)
        left_layout.addLayout(mesh_form)

        mesh_actions = QHBoxLayout()
        self.mesh_preview_button = QPushButton("Preview Mesh Rules", left_card)
        self.mesh_apply_button = QPushButton("Apply to Selected", left_card)
        self.mesh_preview_button.clicked.connect(self.meshPreviewRequested.emit)
        self.mesh_apply_button.clicked.connect(self.meshApplyRequested.emit)
        mesh_actions.addWidget(self.mesh_preview_button)
        mesh_actions.addWidget(self.mesh_apply_button)
        left_layout.addLayout(mesh_actions)

        self.mesh_rule_table = QTableWidget(left_card)
        self.mesh_rule_table.setColumnCount(4)
        self.mesh_rule_table.setHorizontalHeaderLabels(("Target", "Priority", "Mode", "Size"))
        left_layout.addWidget(self.mesh_rule_table, 1)

        right_card = QFrame(page)
        right_card.setObjectName("panelCard")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(10)
        right_layout.addWidget(QLabel("Mesh Diagnostics", right_card))
        self.mesh_summary_label = QLabel("No mesh diagnostics yet.", right_card)
        self.mesh_summary_label.setObjectName("sectionCaption")
        self.mesh_summary_label.setWordWrap(True)
        right_layout.addWidget(self.mesh_summary_label)
        self.mesh_diagnostics_list = QListWidget(right_card)
        right_layout.addWidget(self.mesh_diagnostics_list, 1)

        splitter.addWidget(left_card)
        splitter.addWidget(right_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
        return page

    def _build_solve_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        splitter = QSplitter(Qt.Horizontal, page)

        setup_card = QFrame(page)
        setup_card.setObjectName("panelCard")
        setup_layout = QVBoxLayout(setup_card)
        setup_layout.setContentsMargins(16, 16, 16, 16)
        setup_layout.setSpacing(10)
        setup_layout.addWidget(QLabel("Solve Setup", setup_card))
        solve_form = QFormLayout()
        self.solve_mode_combo = QComboBox(setup_card)
        self.solve_mode_combo.addItems(("Steady State", "Transient"))
        self.solve_iteration_spin = QSpinBox(setup_card)
        self.solve_iteration_spin.setRange(1, 5000)
        self.solve_iteration_spin.setValue(250)
        self.solve_convergence_edit = QLineEdit("1e-4", setup_card)
        self.solve_ambient_edit = QLineEdit("25", setup_card)
        self.solve_radiation_check = QCheckBox("Enable radiation model", setup_card)
        solve_form.addRow("Analysis", self.solve_mode_combo)
        solve_form.addRow("Iterations", self.solve_iteration_spin)
        solve_form.addRow("Convergence", self.solve_convergence_edit)
        solve_form.addRow("Ambient (C)", self.solve_ambient_edit)
        solve_form.addRow("Radiation", self.solve_radiation_check)
        setup_layout.addLayout(solve_form)
        solve_actions = QHBoxLayout()
        self.solve_validate_button = QPushButton("Validate Setup", setup_card)
        self.solve_run_button = QPushButton("Queue Solve", setup_card)
        self.solve_validate_button.clicked.connect(self.solveValidateRequested.emit)
        self.solve_run_button.clicked.connect(self.solveRunRequested.emit)
        solve_actions.addWidget(self.solve_validate_button)
        solve_actions.addWidget(self.solve_run_button)
        setup_layout.addLayout(solve_actions)
        self.solve_status_label = QLabel("Solver is idle. Adjust parameters and queue a run.", setup_card)
        self.solve_status_label.setObjectName("sectionCaption")
        self.solve_status_label.setWordWrap(True)
        setup_layout.addWidget(self.solve_status_label)
        setup_layout.addStretch(1)

        monitors_card = QFrame(page)
        monitors_card.setObjectName("panelCard")
        monitors_layout = QVBoxLayout(monitors_card)
        monitors_layout.setContentsMargins(16, 16, 16, 16)
        monitors_layout.setSpacing(10)
        monitors_layout.addWidget(QLabel("Monitors & Queue", monitors_card))
        self.monitor_table = QTableWidget(monitors_card)
        self.monitor_table.setColumnCount(3)
        self.monitor_table.setHorizontalHeaderLabels(("Name", "Type", "Target"))
        monitors_layout.addWidget(self.monitor_table, 1)
        self.solve_queue_notes = QPlainTextEdit(monitors_card)
        self.solve_queue_notes.setPlaceholderText("Run notes, orchestration hints, or operator comments.")
        monitors_layout.addWidget(self.solve_queue_notes, 1)

        splitter.addWidget(setup_card)
        splitter.addWidget(monitors_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
        return page

    def _build_results_page(self) -> QWidget:
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        splitter = QSplitter(Qt.Horizontal, page)

        reports_card = QFrame(page)
        reports_card.setObjectName("panelCard")
        reports_layout = QVBoxLayout(reports_card)
        reports_layout.setContentsMargins(16, 16, 16, 16)
        reports_layout.setSpacing(10)
        reports_layout.addWidget(QLabel("Results Browser", reports_card))
        self.results_metric_table = QTableWidget(reports_card)
        self.results_metric_table.setColumnCount(3)
        self.results_metric_table.setHorizontalHeaderLabels(("Metric", "Value", "Unit"))
        reports_layout.addWidget(self.results_metric_table, 1)
        results_actions = QHBoxLayout()
        self.results_refresh_button = QPushButton("Refresh Metrics", reports_card)
        self.results_export_button = QPushButton("Export Report", reports_card)
        self.results_refresh_button.clicked.connect(self.resultsRefreshRequested.emit)
        self.results_export_button.clicked.connect(self.resultsExportRequested.emit)
        results_actions.addWidget(self.results_refresh_button)
        results_actions.addWidget(self.results_export_button)
        reports_layout.addLayout(results_actions)

        detail_card = QFrame(page)
        detail_card.setObjectName("panelCard")
        detail_layout = QVBoxLayout(detail_card)
        detail_layout.setContentsMargins(16, 16, 16, 16)
        detail_layout.setSpacing(10)
        detail_layout.addWidget(QLabel("Post-processing Notes", detail_card))
        self.results_summary_label = QLabel("No result summary available yet.", detail_card)
        self.results_summary_label.setObjectName("sectionCaption")
        self.results_summary_label.setWordWrap(True)
        self.results_notes = QPlainTextEdit(detail_card)
        self.results_notes.setPlaceholderText("Use this pane to summarize thermal hotspots, flow observations, or report-generation notes.")
        detail_layout.addWidget(self.results_summary_label)
        detail_layout.addWidget(self.results_notes, 1)

        splitter.addWidget(reports_card)
        splitter.addWidget(detail_card)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
        return page

    def set_header(self, *, project_name: str, backend_text: str) -> None:
        self.project_title.setText(project_name or "Icepak Frontend Workbench")
        self.backend_chip.setText(backend_text)

    def set_scene(self, records: tuple[RenderBlock, ...], selected_node_id: str, render_unit: str) -> None:
        self.viewport.set_scene(records, selected_node_id, render_unit)

    def reset_view(self) -> None:
        self.viewport.reset_view()

    def set_scene_summary(self, *, node_count: int, render_count: int, selected_name: str, render_unit: str) -> None:
        selected_label = selected_name or "none"
        unit_suffix = f" ({render_unit})" if render_unit else ""
        self.scene_summary.setText(
            f"{node_count} tree nodes | {render_count} render blocks{unit_suffix} | current selection: {selected_label}"
        )
        self.mesh_summary_label.setText(
            f"Global mesh editor active. Current scene contains {render_count} render blocks{unit_suffix}; selection: {selected_label}."
        )
        self.results_summary_label.setText(
            f"Result browser is bound to the current scene: {node_count} nodes, {render_count} render blocks{unit_suffix}, selected object {selected_label}."
        )
        self._populate_mesh_rule_table(render_count)
        self._populate_monitor_table(selected_label)
        self._populate_results_table(node_count, render_count, render_unit)

    def _populate_mesh_rule_table(self, render_count: int) -> None:
        rows = min(max(render_count, 1), 5)
        self.mesh_rule_table.setRowCount(rows)
        presets = (
            ("CPU*", "300", "Wildcard", "1.5"),
            ("VRM*", "250", "Wildcard", "2.0"),
            ("FanZone*", "200", "Wildcard", "4.0"),
            ("HeatSink*", "180", "Wildcard", "2.5"),
            ("PCB*", "150", "Wildcard", "3.0"),
        )
        self.mesh_diagnostics_list.clear()
        for row_index in range(rows):
            for column_index, value in enumerate(presets[row_index]):
                self.mesh_rule_table.setItem(row_index, column_index, QTableWidgetItem(value))
            self.mesh_diagnostics_list.addItem(QListWidgetItem(f"Rule {row_index + 1}: estimated target count ready for preview"))
        self.mesh_rule_table.resizeColumnsToContents()

    def _populate_monitor_table(self, selected_label: str) -> None:
        monitors = (
            ("Board Max Temp", "Temperature", selected_label or "Board"),
            ("Outlet Flow", "Mass Flow", "Outlet_1"),
            ("Fan Pressure", "Pressure", "FanZone_A"),
        )
        self.monitor_table.setRowCount(len(monitors))
        for row_index, row in enumerate(monitors):
            for column_index, value in enumerate(row):
                self.monitor_table.setItem(row_index, column_index, QTableWidgetItem(value))
        self.monitor_table.resizeColumnsToContents()

    def _populate_results_table(self, node_count: int, render_count: int, render_unit: str) -> None:
        metrics = (
            ("Tree Nodes", str(node_count), "count"),
            ("Renderable Blocks", str(render_count), "count"),
            ("Scene Unit", render_unit or "-", "unit"),
            ("Active Workspace", self.workspace_tabs.tabText(self.workspace_tabs.currentIndex()), "page"),
        )
        self.results_metric_table.setRowCount(len(metrics))
        for row_index, row in enumerate(metrics):
            for column_index, value in enumerate(row):
                self.results_metric_table.setItem(row_index, column_index, QTableWidgetItem(value))
        self.results_metric_table.resizeColumnsToContents()

    def set_mesh_backend_result(self, *, report_text: str, table_columns: tuple[str, ...], table_rows: tuple[tuple[str, ...], ...]) -> None:
        self.mesh_summary_label.setText(report_text or "Mesh backend task completed.")
        self.mesh_diagnostics_list.clear()
        if table_columns and table_rows:
            for row in table_rows:
                label = row[1] if len(row) > 1 else row[0]
                minimum = row[2] if len(row) > 2 else ""
                maximum = row[3] if len(row) > 3 else ""
                self.mesh_diagnostics_list.addItem(QListWidgetItem(f"{label}: min {minimum} | max {maximum}"))

    def set_solve_backend_result(self, *, status_text: str, table_columns: tuple[str, ...], table_rows: tuple[tuple[str, ...], ...]) -> None:
        self.solve_status_label.setText(status_text)
        self.monitor_table.setRowCount(len(table_rows))
        for row_index, row in enumerate(table_rows):
            for column_index in range(min(3, len(row))):
                self.monitor_table.setItem(row_index, column_index, QTableWidgetItem(row[column_index]))
        self.monitor_table.resizeColumnsToContents()

    def set_results_backend_result(self, *, summary_text: str, table_columns: tuple[str, ...], table_rows: tuple[tuple[str, ...], ...]) -> None:
        self.results_summary_label.setText(summary_text)
        self.results_metric_table.setRowCount(len(table_rows))
        for row_index, row in enumerate(table_rows):
            for column_index in range(min(3, len(row))):
                self.results_metric_table.setItem(row_index, column_index, QTableWidgetItem(row[column_index]))
        self.results_metric_table.resizeColumnsToContents()