from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProjectNode:
    node_id: str
    parent_id: str
    name: str
    kind: str
    node_kind: str = "object"
    detail: str = ""
    children: tuple["ProjectNode", ...] = ()


@dataclass(frozen=True)
class PropertyItem:
    name: str
    value: str
    category: str = "General"


@dataclass(frozen=True)
class RenderBlock:
    node_id: str
    object_name: str
    object_type: str
    length_unit: str
    xmin: float
    xmax: float
    ymin: float
    ymax: float
    zmin: float
    zmax: float


@dataclass(frozen=True)
class BackendCommand:
    program: str
    arguments: tuple[str, ...] = ()
    working_directory: str = ""
    env_script: str = ""

    def preview_text(self) -> str:
        args = " ".join(self.arguments)
        command = self.program if not args else f"{self.program} {args}"
        if self.env_script:
            return f"env: {self.env_script}\ncmd: {command}"
        return command


@dataclass(frozen=True)
class BackendJob:
    key: str
    title: str
    status: str
    detail: str
    command: BackendCommand | None = None


@dataclass(frozen=True)
class BackendContextEntry:
    category: str
    key: str
    label: str
    value: str
    unit: str = ""


@dataclass(frozen=True)
class BackendTaskResult:
    command: BackendCommand
    context_entries: tuple[BackendContextEntry, ...] = ()
    table_columns: tuple[str, ...] = ()
    table_rows: tuple[tuple[str, ...], ...] = ()
    report_text: str = ""
    raw_output: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModelTreeScanResult:
    project_input_path: str
    project_dir: str
    command: BackendCommand
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    raw_output: tuple[str, ...] = ()


@dataclass
class WorkbenchDocument:
    project_name: str
    project_path: str
    model_tree: tuple[ProjectNode, ...] = ()
    selected_node_id: str = ""
    properties: tuple[PropertyItem, ...] = ()
    jobs: list[BackendJob] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    node_details: dict[str, dict[str, str]] = field(default_factory=dict)
    last_scan_command: BackendCommand | None = None
    render_blocks: tuple[RenderBlock, ...] = ()
    render_unit: str = ""