from __future__ import annotations

import subprocess
from dataclasses import replace
from pathlib import Path
from typing import Callable

from .mesh_backend import generate_mesh_quality_report
from .models import BackendCommand, BackendContextEntry, BackendTaskResult, ModelTreeScanResult, WorkbenchDocument
from .runtime import build_command, resolve_icepak_bin, resolve_icepak_project
from .tool_types import ToolExecutionResult

LogCallback = Callable[[str], None]

TABLE_COLUMNS_PREFIX = "__QD_TABLE_COLUMNS__\t"
TABLE_ROW_PREFIX = "__QD_TABLE_ROW__\t"
PROGRESS_PREFIX = "__QD_PROGRESS__\t"
DEFAULT_SCENE_TCL = Path(__file__).resolve().parent / "scripts" / "print_block_dimensions.tcl"
SCRIPT_ROOT = Path(__file__).resolve().parent / "scripts"
CONTEXT_PREFIX = "__QD_CONTEXT__\t"


class ClassicIcepakBackend:
    def __init__(self, *, icepak_bin: str = "", env_script: str = "") -> None:
        self.icepak_bin = ""
        self.env_script = ""
        self.set_runtime_config(icepak_bin=icepak_bin, env_script=env_script)

    def set_runtime_config(self, *, icepak_bin: str = "", env_script: str = "") -> None:
        self.icepak_bin = icepak_bin.strip()
        self.env_script = env_script.strip()

    def connect_project(self, document: WorkbenchDocument, project_path: str, log: LogCallback | None = None) -> WorkbenchDocument:
        logger = log or (lambda _message: None)
        if not project_path.strip():
            raise ValueError("Project path is required.")

        resolved_input = Path(project_path).expanduser().resolve()
        resolved_project_dir = resolve_icepak_project(resolved_input)
        logger(f"Resolved project input: {resolved_input}")
        logger(f"Resolved IcepakProj directory: {resolved_project_dir}")
        return replace(document, project_path=str(resolved_input))

    def build_scan_command(self, project_path: str) -> BackendCommand:
        if not project_path.strip():
            raise ValueError("Project path is required.")

        resolved_input = Path(project_path).expanduser().resolve()
        project_dir = resolve_icepak_project(resolved_input)
        resolved_icepak_bin = resolve_icepak_bin(self.icepak_bin or None, self.env_script or None)
        if not DEFAULT_SCENE_TCL.exists():
            raise FileNotFoundError(f"Scene Tcl script not found: {DEFAULT_SCENE_TCL}")

        command = build_command(
            resolved_icepak_bin,
            DEFAULT_SCENE_TCL,
            project_dir,
            self.env_script or None,
        )
        return BackendCommand(
            program=command[0],
            arguments=tuple(command[1:]),
            working_directory=str(project_dir.parent),
            env_script=self.env_script,
        )

    def scan_model_tree(self, project_path: str, log: LogCallback | None = None) -> ModelTreeScanResult:
        logger = log or (lambda _message: None)
        resolved_input = Path(project_path).expanduser().resolve()
        project_dir = resolve_icepak_project(resolved_input)
        resolved_icepak_bin = resolve_icepak_bin(self.icepak_bin or None, self.env_script or None)
        if not DEFAULT_SCENE_TCL.exists():
            raise FileNotFoundError(f"Scene Tcl script not found: {DEFAULT_SCENE_TCL}")

        raw_command = build_command(
            resolved_icepak_bin,
            DEFAULT_SCENE_TCL,
            project_dir,
            self.env_script or None,
        )
        command = BackendCommand(
            program=raw_command[0],
            arguments=tuple(raw_command[1:]),
            working_directory=str(project_dir.parent),
            env_script=self.env_script,
        )

        logger(f"Icepak project input: {resolved_input}")
        logger(f"Icepak project dir: {project_dir}")
        logger(f"Icepak backend: {resolved_icepak_bin}")
        logger(f"Scene Tcl: {DEFAULT_SCENE_TCL}")
        logger(f"Running command:\n{command.preview_text()}")

        columns: list[str] = []
        rows: list[tuple[str, ...]] = []
        raw_output: list[str] = []
        process = subprocess.Popen(
            raw_command,
            cwd=str(project_dir.parent),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            bufsize=1,
        )

        assert process.stdout is not None
        for line in process.stdout:
            stripped = line.rstrip("\r\n")
            if stripped.startswith(PROGRESS_PREFIX):
                parts = stripped[len(PROGRESS_PREFIX) :].split("\t")
                if len(parts) >= 4:
                    logger(parts[3])
                continue
            if stripped.startswith(TABLE_COLUMNS_PREFIX):
                columns = stripped[len(TABLE_COLUMNS_PREFIX) :].split("\t")
                continue
            if stripped.startswith(TABLE_ROW_PREFIX):
                rows.append(tuple(stripped[len(TABLE_ROW_PREFIX) :].split("\t")))
                continue
            raw_output.append(stripped)
            if stripped:
                logger(stripped)

        exit_code = process.wait()
        if exit_code != 0:
            tail = "\n".join(raw_output[-20:]).strip()
            raise RuntimeError(tail or f"Icepak scene scan failed with exit code {exit_code}.")
        if not columns:
            raise RuntimeError("Icepak scene scan returned no table columns.")

        return ModelTreeScanResult(
            project_input_path=str(resolved_input),
            project_dir=str(project_dir),
            command=command,
            columns=tuple(columns),
            rows=tuple(rows),
            raw_output=tuple(raw_output),
        )

    def describe_backend(self) -> str:
        if self.icepak_bin and self.env_script:
            return f"Icepak: {self.icepak_bin} | env: {self.env_script}"
        if self.icepak_bin:
            return f"Icepak: {self.icepak_bin}"
        if self.env_script:
            return f"Icepak auto-discovery | env: {self.env_script}"
        return "Icepak auto-discovery with no env script configured."

    def run_mesh_quality(self, project_path: str, mesh_parameters: dict[str, str], log: LogCallback | None = None) -> ToolExecutionResult:
        return generate_mesh_quality_report(
            input_path=project_path,
            icepak_bin=self.icepak_bin or None,
            env_script=self.env_script or None,
            mesh_parameters=mesh_parameters,
            log=log,
            progress=None,
        )

    def validate_solve_setup(self, project_path: str, log: LogCallback | None = None) -> BackendTaskResult:
        return self._run_backend_script(project_path, SCRIPT_ROOT / "validate_solve_setup.tcl", log)

    def queue_solve(self, project_path: str, log: LogCallback | None = None) -> BackendTaskResult:
        return self._run_backend_script(project_path, SCRIPT_ROOT / "queue_solve.tcl", log)

    def collect_results_summary(self, project_path: str, log: LogCallback | None = None) -> BackendTaskResult:
        return self._run_backend_script(project_path, SCRIPT_ROOT / "collect_results_summary.tcl", log)

    def _run_backend_script(self, project_path: str, script_path: Path, log: LogCallback | None = None) -> BackendTaskResult:
        logger = log or (lambda _message: None)
        resolved_input = Path(project_path).expanduser().resolve()
        project_dir = resolve_icepak_project(resolved_input)
        resolved_icepak_bin = resolve_icepak_bin(self.icepak_bin or None, self.env_script or None)
        if not script_path.exists():
            raise FileNotFoundError(f"Backend script not found: {script_path}")

        raw_command = build_command(
            resolved_icepak_bin,
            script_path,
            project_dir,
            self.env_script or None,
        )
        command = BackendCommand(
            program=raw_command[0],
            arguments=tuple(raw_command[1:]),
            working_directory=str(project_dir.parent),
            env_script=self.env_script,
        )

        columns: list[str] = []
        rows: list[tuple[str, ...]] = []
        context_entries: list[BackendContextEntry] = []
        raw_output: list[str] = []

        logger(f"Icepak project input: {resolved_input}")
        logger(f"Icepak backend: {resolved_icepak_bin}")
        logger(f"Backend Tcl: {script_path}")
        logger(f"Running command:\n{command.preview_text()}")

        process = subprocess.Popen(
            raw_command,
            cwd=str(project_dir.parent),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            bufsize=1,
        )

        assert process.stdout is not None
        for line in process.stdout:
            stripped = line.rstrip("\r\n")
            if stripped.startswith(PROGRESS_PREFIX):
                parts = stripped[len(PROGRESS_PREFIX) :].split("\t")
                if len(parts) >= 4:
                    logger(parts[3])
                continue
            if stripped.startswith(TABLE_COLUMNS_PREFIX):
                columns = stripped[len(TABLE_COLUMNS_PREFIX) :].split("\t")
                continue
            if stripped.startswith(TABLE_ROW_PREFIX):
                rows.append(tuple(stripped[len(TABLE_ROW_PREFIX) :].split("\t")))
                continue
            if stripped.startswith(CONTEXT_PREFIX):
                parts = stripped[len(CONTEXT_PREFIX) :].split("\t")
                if len(parts) >= 5:
                    context_entries.append(
                        BackendContextEntry(
                            category=parts[0],
                            key=parts[1],
                            label=parts[2],
                            value=parts[3],
                            unit=parts[4],
                        )
                    )
                continue
            raw_output.append(stripped)
            if stripped:
                logger(stripped)

        exit_code = process.wait()
        if exit_code != 0:
            tail = "\n".join(raw_output[-20:]).strip()
            raise RuntimeError(tail or f"Backend script failed with exit code {exit_code}.")

        return BackendTaskResult(
            command=command,
            context_entries=tuple(context_entries),
            table_columns=tuple(columns),
            table_rows=tuple(rows),
            raw_output=tuple(raw_output),
        )