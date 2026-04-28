from __future__ import annotations

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QFileDialog,
    QStatusBar,
    QToolBar,
)

from .backend import ClassicIcepakBackend
from .panels import BrowserDock, EditorDock, OutputDock, WorkspaceCentral
from .theme import workbench_style_sheet
from .workbench_state import (
    append_log,
    apply_model_tree_scan,
    apply_project_connection,
    build_initial_document,
    select_node,
    update_job,
)


class IcepakWorkbenchWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("QQxiaoming", "Icepak Frontend Workbench")
        self.backend = ClassicIcepakBackend(
            icepak_bin=str(self.settings.value("runtime/icepak_bin", "") or ""),
            env_script=str(self.settings.value("runtime/env_script", "") or ""),
        )
        self.document = build_initial_document()

        self.setWindowTitle("Icepak Frontend Workbench")
        self.resize(1480, 920)
        self.setStyleSheet(workbench_style_sheet())

        self._build_menu()
        self._build_toolbar()
        self._build_central_view()
        self._build_docks()
        self._build_status_bar()
        self._configure_dock_layout()
        self._bind_state()

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        connect_action = QAction("Connect Project", self)
        connect_action.triggered.connect(self.connect_project)
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(connect_action)
        file_menu.addSeparator()
        file_menu.addAction(exit_action)

        run_menu = self.menuBar().addMenu("Run")
        scan_action = QAction("Sync Model Tree", self)
        scan_action.triggered.connect(self.sync_model_tree)
        run_menu.addAction(scan_action)

        help_menu = self.menuBar().addMenu("Help")
        about_action = QAction("About Scaffold", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Main", self)
        toolbar.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, toolbar)

        self.icepak_bin_edit = QLineEdit(self.backend.icepak_bin, self)
        self.icepak_bin_edit.setPlaceholderText("Icepak executable path")
        self.icepak_bin_edit.setMinimumWidth(280)

        self.env_script_edit = QLineEdit(self.backend.env_script, self)
        self.env_script_edit.setPlaceholderText("Environment script path (.sh/.bat/.cmd)")
        self.env_script_edit.setMinimumWidth(280)

        self.project_path_edit = QLineEdit(self.document.project_path, self)
        self.project_path_edit.setPlaceholderText("Project path")
        self.project_path_edit.setMinimumWidth(320)

        browse_icepak_button = QPushButton("...", self)
        browse_icepak_button.setToolTip("Browse Icepak executable")
        browse_icepak_button.clicked.connect(self.browse_icepak_bin)

        browse_env_button = QPushButton("...", self)
        browse_env_button.setToolTip("Browse environment script")
        browse_env_button.clicked.connect(self.browse_env_script)

        browse_project_button = QPushButton("...", self)
        browse_project_button.setToolTip("Browse project file or project directory")
        browse_project_button.clicked.connect(self.browse_project_path)

        apply_runtime_button = QPushButton("Apply Runtime", self)
        apply_runtime_button.clicked.connect(self.apply_runtime_config)

        connect_button = QPushButton("Connect", self)
        connect_button.clicked.connect(self.connect_project)
        connect_button.setObjectName("accentButton")

        sync_button = QPushButton("Sync Tree", self)
        sync_button.clicked.connect(self.sync_model_tree)

        toolbar.addWidget(QLabel("Icepak", self))
        toolbar.addWidget(self.icepak_bin_edit)
        toolbar.addWidget(browse_icepak_button)
        toolbar.addWidget(QLabel("Env", self))
        toolbar.addWidget(self.env_script_edit)
        toolbar.addWidget(browse_env_button)
        toolbar.addWidget(apply_runtime_button)
        toolbar.addSeparator()
        toolbar.addWidget(QLabel("Project", self))
        toolbar.addWidget(self.project_path_edit)
        toolbar.addWidget(browse_project_button)
        toolbar.addWidget(connect_button)
        toolbar.addSeparator()
        toolbar.addWidget(sync_button)

    def _build_central_view(self) -> None:
        self.workspace = WorkspaceCentral(self)
        self.workspace.connectRequested.connect(self.connect_project)
        self.workspace.syncRequested.connect(self.sync_model_tree)
        self.workspace.resetViewRequested.connect(self.reset_view)
        self.workspace.meshPreviewRequested.connect(self.run_mesh_preview)
        self.workspace.meshApplyRequested.connect(self.run_mesh_apply_selected)
        self.workspace.solveValidateRequested.connect(self.run_solve_validate)
        self.workspace.solveRunRequested.connect(self.run_solve_queue)
        self.workspace.resultsRefreshRequested.connect(self.run_results_refresh)
        self.workspace.resultsExportRequested.connect(self.export_results_report)
        self.setCentralWidget(self.workspace)

    def _build_docks(self) -> None:
        self.browser_dock = BrowserDock(self)
        self.editor_dock = EditorDock(self)
        self.output_dock = OutputDock(self)

        self.addDockWidget(Qt.LeftDockWidgetArea, self.browser_dock)
        self.addDockWidget(Qt.RightDockWidgetArea, self.editor_dock)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.output_dock)

        self.browser_dock.nodeSelected.connect(self.on_node_selected)
        self.browser_dock.focusRequested.connect(self.focus_selection)
        self.browser_dock.hideRequested.connect(self.hide_selection)
        self.browser_dock.isolateRequested.connect(self.isolate_selection)
        self.browser_dock.showAllRequested.connect(self.show_all_nodes)
        self.browser_dock.zoomRequested.connect(self.zoom_to_selection)
        self.editor_dock.resetViewRequested.connect(self.reset_view)

    def _configure_dock_layout(self) -> None:
        self.setDockOptions(
            QMainWindow.AllowNestedDocks
            | QMainWindow.AllowTabbedDocks
            | QMainWindow.AnimatedDocks
        )
        self.browser_dock.setMinimumWidth(340)
        self.editor_dock.setMinimumWidth(360)
        self.output_dock.setMinimumHeight(220)

    def _build_status_bar(self) -> None:
        status = QStatusBar(self)
        status.showMessage("Workbench scaffold ready")
        self.setStatusBar(status)

    def _bind_state(self) -> None:
        self.project_path_edit.setText(self.document.project_path)
        self.icepak_bin_edit.setText(self.backend.icepak_bin)
        self.env_script_edit.setText(self.backend.env_script)
        self.browser_dock.set_nodes(self.document.model_tree, self.document.selected_node_id)
        self.browser_dock.set_project_context(
            project_name=self.document.project_name,
            project_path=self.document.project_path,
            runtime_text=self.backend.describe_backend(),
            node_count=len(self.document.node_details),
            render_count=len(self.document.render_blocks),
            render_unit=self.document.render_unit,
        )
        self.editor_dock.set_properties(self.document.properties)
        self.editor_dock.set_selection_context(
            node_details=self.document.node_details.get(self.document.selected_node_id),
            render_count=len(self.document.render_blocks),
            render_unit=self.document.render_unit,
        )
        self.output_dock.set_jobs(self.document.jobs)
        self.output_dock.set_logs(self.document.logs)
        self.workspace.set_header(project_name=self.document.project_name, backend_text=self.backend.describe_backend())
        self.workspace.set_scene(self.document.render_blocks, self.document.selected_node_id, self.document.render_unit)
        self.workspace.set_scene_summary(
            node_count=len(self.document.node_details),
            render_count=len(self.document.render_blocks),
            selected_name=self.document.node_details.get(self.document.selected_node_id, {}).get("object_name", ""),
            render_unit=self.document.render_unit,
        )

    def apply_runtime_config(self) -> None:
        self._sync_backend_from_inputs()
        self._append_log("Runtime configuration updated from toolbar inputs.")
        self._bind_state()
        self.statusBar().showMessage("Runtime configuration updated")

    def _sync_backend_from_inputs(self) -> None:
        icepak_bin = self.icepak_bin_edit.text().strip()
        env_script = self.env_script_edit.text().strip()
        self.backend.set_runtime_config(icepak_bin=icepak_bin, env_script=env_script)
        self.settings.setValue("runtime/icepak_bin", icepak_bin)
        self.settings.setValue("runtime/env_script", env_script)

    def browse_icepak_bin(self) -> None:
        start_path = self.icepak_bin_edit.text().strip() or str(self.settings.value("runtime/icepak_bin", "") or "")
        file_path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Select Icepak Executable",
            start_path,
            "Executables (*.exe *.bat *.cmd);;All Files (*)",
        )
        if file_path:
            self.icepak_bin_edit.setText(file_path)

    def browse_env_script(self) -> None:
        start_path = self.env_script_edit.text().strip() or str(self.settings.value("runtime/env_script", "") or "")
        file_path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Select Environment Script",
            start_path,
            "Scripts (*.sh *.bat *.cmd);;All Files (*)",
        )
        if file_path:
            self.env_script_edit.setText(file_path)

    def browse_project_path(self) -> None:
        start_path = self.project_path_edit.text().strip() or self.document.project_path
        file_path, _selected_filter = QFileDialog.getOpenFileName(
            self,
            "Select Icepak Project File",
            start_path,
            "Workbench Projects (*.wbpj);;All Files (*)",
        )
        if file_path:
            self.project_path_edit.setText(file_path)
            return

        directory_path = QFileDialog.getExistingDirectory(
            self,
            "Select Project Directory",
            start_path,
        )
        if directory_path:
            self.project_path_edit.setText(directory_path)

    def connect_project(self) -> None:
        try:
            self._sync_backend_from_inputs()
            project_path = self.project_path_edit.text().strip()
            connected = self.backend.connect_project(self.document, project_path, self._append_log)
            self.document = apply_project_connection(self.document, connected.project_path, connected.project_path)
            self._append_log("Project connection ready. You can sync the model tree now.")
            self._bind_state()
            self.statusBar().showMessage(f"Connected project: {self.document.project_path}")
        except Exception as exc:
            QMessageBox.warning(self, "Connect Project Failed", str(exc))

    def sync_model_tree(self) -> None:
        try:
            self._sync_backend_from_inputs()
            command = self.backend.build_scan_command(self.document.project_path)
            self.document = update_job(self.document, "scan-tree", status="running", detail="Scanning Icepak model tree")
            self.document.jobs = [
                job.__class__(job.key, job.title, job.status, job.detail, command if job.key == "scan-tree" else job.command)
                for job in self.document.jobs
            ]
            self.output_dock.set_jobs(self.document.jobs)
            self.statusBar().showMessage("Syncing model tree...")
            scan_result = self.backend.scan_model_tree(self.document.project_path, self._append_log)
            self.document = apply_model_tree_scan(self.document, scan_result)
            self._bind_state()
            self.statusBar().showMessage("Model tree sync complete")
        except Exception as exc:
            self.document = update_job(self.document, "scan-tree", status="failed", detail=str(exc))
            self.output_dock.set_jobs(self.document.jobs)
            self._append_log(f"Model tree sync failed: {exc}")
            self.statusBar().showMessage("Model tree sync failed")
            QMessageBox.warning(self, "Sync Model Tree Failed", str(exc))

    def on_node_selected(self, node_id: str) -> None:
        self.document = select_node(self.document, node_id)
        self.editor_dock.set_properties(self.document.properties)
        self.editor_dock.set_selection_context(
            node_details=self.document.node_details.get(self.document.selected_node_id),
            render_count=len(self.document.render_blocks),
            render_unit=self.document.render_unit,
        )
        self.workspace.set_scene(self.document.render_blocks, self.document.selected_node_id, self.document.render_unit)
        self.workspace.set_scene_summary(
            node_count=len(self.document.node_details),
            render_count=len(self.document.render_blocks),
            selected_name=self.document.node_details.get(self.document.selected_node_id, {}).get("object_name", ""),
            render_unit=self.document.render_unit,
        )
        self._append_log(f"Selected node: {node_id}")

    def focus_selection(self, node_id: str) -> None:
        self.on_node_selected(node_id)
        self.workspace.workspace_tabs.setCurrentIndex(0)
        target_ids = self._resolve_render_target_ids(node_id)
        if target_ids:
            self.workspace.viewport.zoom_to_nodes(target_ids)
        self.statusBar().showMessage(f"Focused selection in viewport: {node_id}")

    def reset_view(self) -> None:
        self.workspace.reset_view()
        self.statusBar().showMessage("Viewport reset")

    def hide_selection(self, node_id: str) -> None:
        target_ids = self._resolve_render_target_ids(node_id)
        if not target_ids:
            self.statusBar().showMessage("Selected node has no renderable block")
            return
        self.workspace.viewport.hide_nodes(target_ids)
        self.statusBar().showMessage(f"Hidden {len(target_ids)} node(s) in viewport")

    def isolate_selection(self, node_id: str) -> None:
        target_ids = self._resolve_render_target_ids(node_id)
        if not target_ids:
            self.statusBar().showMessage("Selected node has no renderable block")
            return
        self.workspace.viewport.isolate_nodes(target_ids)
        self.workspace.viewport.zoom_to_nodes(target_ids)
        self.statusBar().showMessage(f"Isolated {len(target_ids)} node(s) in viewport")

    def show_all_nodes(self) -> None:
        self.workspace.viewport.show_all_nodes()
        self.statusBar().showMessage("All viewport nodes are visible")

    def zoom_to_selection(self, node_id: str) -> None:
        target_ids = self._resolve_render_target_ids(node_id)
        if not target_ids:
            self.statusBar().showMessage("Selected node has no renderable block")
            return
        self.workspace.viewport.zoom_to_nodes(target_ids)
        self.statusBar().showMessage(f"Zoomed to {len(target_ids)} node(s)")

    def _resolve_render_target_ids(self, node_id: str) -> set[str]:
        render_ids = {record.node_id for record in self.document.render_blocks}
        if node_id in render_ids:
            return {node_id}
        node_details = self.document.node_details.get(node_id, {})
        parent_id = node_details.get("parent_id", "")
        if parent_id in render_ids:
            return {parent_id}
        object_name = node_details.get("object_name", "")
        return {record.node_id for record in self.document.render_blocks if record.object_name == object_name}

    def _build_mesh_parameters(self, *, selected_only: bool) -> dict[str, str]:
        mesh_parameters: dict[str, str] = {
            "input_path": self.document.project_path,
            "grid_size_x": self.workspace.mesh_global_x_edit.text().strip(),
            "grid_size_y": self.workspace.mesh_global_y_edit.text().strip(),
            "grid_size_z": self.workspace.mesh_global_z_edit.text().strip(),
            "grid_sep_x": self.workspace.mesh_gap_edit.text().strip(),
            "grid_sep_y": self.workspace.mesh_gap_edit.text().strip(),
            "grid_sep_z": self.workspace.mesh_gap_edit.text().strip(),
            "grid_enable_prism_layer": "1" if self.workspace.mesh_prism_check.isChecked() else "0",
        }
        if selected_only:
            selected_name = self.document.node_details.get(self.document.selected_node_id, {}).get("object_name", "")
            if selected_name:
                from .mesh_rules import MeshRefinementRule, serialize_mesh_refinement_rules

                serialized = serialize_mesh_refinement_rules(
                    [
                        MeshRefinementRule(
                            name=f"Selected {selected_name}",
                            enabled=True,
                            priority=200,
                            match_mode="exact",
                            patterns=[selected_name],
                            overrides={
                                "grid_size_x": mesh_parameters["grid_size_x"] or "3.0",
                                "grid_size_y": mesh_parameters["grid_size_y"] or "3.0",
                                "grid_size_z": mesh_parameters["grid_size_z"] or "3.0",
                            },
                        )
                    ]
                )
                mesh_parameters["mesh_refinement_rules"] = serialized
        return mesh_parameters

    def run_mesh_preview(self) -> None:
        try:
            self._sync_backend_from_inputs()
            mesh_result = self.backend.run_mesh_quality(self.document.project_path, self._build_mesh_parameters(selected_only=False), self._append_log)
            self.workspace.set_mesh_backend_result(
                report_text=mesh_result.report_text or "Mesh quality run completed.",
                table_columns=mesh_result.table_data.columns if mesh_result.table_data is not None else (),
                table_rows=mesh_result.table_data.rows if mesh_result.table_data is not None else (),
            )
            self.statusBar().showMessage("Mesh preview completed")
        except Exception as exc:
            QMessageBox.warning(self, "Mesh Preview Failed", str(exc))
            self._append_log(f"Mesh preview failed: {exc}")

    def run_mesh_apply_selected(self) -> None:
        try:
            self._sync_backend_from_inputs()
            mesh_result = self.backend.run_mesh_quality(self.document.project_path, self._build_mesh_parameters(selected_only=True), self._append_log)
            self.workspace.set_mesh_backend_result(
                report_text=mesh_result.report_text or "Selected-object mesh task completed.",
                table_columns=mesh_result.table_data.columns if mesh_result.table_data is not None else (),
                table_rows=mesh_result.table_data.rows if mesh_result.table_data is not None else (),
            )
            self.statusBar().showMessage("Selected-object mesh task completed")
        except Exception as exc:
            QMessageBox.warning(self, "Mesh Apply Failed", str(exc))
            self._append_log(f"Selected-object mesh task failed: {exc}")

    def run_solve_validate(self) -> None:
        try:
            self._sync_backend_from_inputs()
            result = self.backend.validate_solve_setup(self.document.project_path, self._append_log)
            status_text = "; ".join(f"{entry.label}: {entry.value}" for entry in result.context_entries) or "Solve setup validation completed."
            self.workspace.set_solve_backend_result(
                status_text=status_text,
                table_columns=result.table_columns,
                table_rows=result.table_rows,
            )
            self.statusBar().showMessage("Solve validation completed")
        except Exception as exc:
            QMessageBox.warning(self, "Solve Validation Failed", str(exc))
            self._append_log(f"Solve validation failed: {exc}")

    def run_solve_queue(self) -> None:
        try:
            self._sync_backend_from_inputs()
            result = self.backend.queue_solve(self.document.project_path, self._append_log)
            status_text = "; ".join(f"{entry.label}: {entry.value}" for entry in result.context_entries) or "Solve task queued."
            self.workspace.set_solve_backend_result(
                status_text=status_text,
                table_columns=result.table_columns,
                table_rows=result.table_rows,
            )
            self.statusBar().showMessage("Solve command queued")
        except Exception as exc:
            QMessageBox.warning(self, "Queue Solve Failed", str(exc))
            self._append_log(f"Queue solve failed: {exc}")

    def run_results_refresh(self) -> None:
        try:
            self._sync_backend_from_inputs()
            result = self.backend.collect_results_summary(self.document.project_path, self._append_log)
            summary_text = "; ".join(f"{entry.label}: {entry.value}" for entry in result.context_entries) or "Results summary refreshed."
            self.workspace.set_results_backend_result(
                summary_text=summary_text,
                table_columns=result.table_columns,
                table_rows=result.table_rows,
            )
            self.statusBar().showMessage("Results refreshed")
        except Exception as exc:
            QMessageBox.warning(self, "Refresh Results Failed", str(exc))
            self._append_log(f"Refresh results failed: {exc}")

    def export_results_report(self) -> None:
        file_path, _selected_filter = QFileDialog.getSaveFileName(
            self,
            "Export Results Report",
            "results_report.txt",
            "Text Files (*.txt);;All Files (*)",
        )
        if not file_path:
            return
        lines = [self.workspace.results_summary_label.text(), "", self.workspace.results_notes.toPlainText().strip()]
        with open(file_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines).strip() + "\n")
        self.statusBar().showMessage(f"Exported results report: {file_path}")

    def show_about(self) -> None:
        QMessageBox.information(
            self,
            "About Scaffold",
            "This directory contains a new standalone Icepak-style workbench scaffold.\n"
            "It is intentionally separated from the current launcher codebase.",
        )

    def _append_log(self, message: str) -> None:
        self.document = append_log(self.document, message)
        self.output_dock.set_logs(self.document.logs)