from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .models import BackendCommand, BackendJob, ModelTreeScanResult, ProjectNode, PropertyItem, RenderBlock, WorkbenchDocument


ROOT_NODE_ID = "__root__"


def build_initial_document() -> WorkbenchDocument:
    jobs = [
        BackendJob(
            key="scan-tree",
            title="模型树同步",
            status="idle",
            detail="等待连接 Icepak 工程",
        ),
        BackendJob(
            key="mesh-preview",
            title="网格规则预检",
            status="idle",
            detail="等待用户触发",
            command=BackendCommand(
                program="icepak",
                arguments=("-batch", "-run_script", "preview_mesh_rules.tcl", "demo_project"),
            ),
        ),
    ]
    logs = [
        "Workbench ready.",
        "Waiting for a Classic Icepak project.",
    ]
    return WorkbenchDocument(
        project_name="Icepak Frontend Workbench",
        project_path="",
        jobs=jobs,
        logs=logs,
    )


def _row_maps(columns: tuple[str, ...], rows: tuple[tuple[str, ...], ...]) -> dict[str, dict[str, str]]:
    index_map = {column: index for index, column in enumerate(columns)}
    required = ("node_id", "parent_id", "node_kind", "object_type", "object_name", "detail")
    missing = [column for column in required if column not in index_map]
    if missing:
        raise ValueError(f"Model tree output missing columns: {', '.join(missing)}")

    row_lookup: dict[str, dict[str, str]] = {}
    for row in rows:
        node_id = row[index_map["node_id"]].strip()
        if not node_id:
            continue
        row_lookup[node_id] = {
            column: row[position].strip() if position < len(row) else ""
            for column, position in index_map.items()
        }
        if not row_lookup[node_id].get("parent_id"):
            row_lookup[node_id]["parent_id"] = ROOT_NODE_ID
        if not row_lookup[node_id].get("node_kind"):
            row_lookup[node_id]["node_kind"] = "object"
        if not row_lookup[node_id].get("object_type"):
            row_lookup[node_id]["object_type"] = "unknown"
    return row_lookup


def _build_tree(node_lookup: dict[str, dict[str, str]]) -> tuple[ProjectNode, ...]:
    children_by_parent: dict[str, list[str]] = {}
    for node_id, row in node_lookup.items():
        parent_id = row.get("parent_id", ROOT_NODE_ID) or ROOT_NODE_ID
        children_by_parent.setdefault(parent_id, []).append(node_id)

    def build_node(node_id: str) -> ProjectNode:
        row = node_lookup[node_id]
        child_ids = children_by_parent.get(node_id, [])
        child_nodes = tuple(build_node(child_id) for child_id in child_ids if child_id in node_lookup)
        detail = row.get("detail", "")
        if not detail and child_nodes:
            detail = f"{len(child_nodes)} child nodes"
        return ProjectNode(
            node_id=node_id,
            parent_id=row.get("parent_id", ROOT_NODE_ID) or ROOT_NODE_ID,
            name=row.get("object_name", node_id),
            kind=row.get("object_type", "unknown"),
            node_kind=row.get("node_kind", "object"),
            detail=detail,
            children=child_nodes,
        )

    root_nodes: list[ProjectNode] = []
    for node_id, row in node_lookup.items():
        parent_id = row.get("parent_id", ROOT_NODE_ID) or ROOT_NODE_ID
        if parent_id == ROOT_NODE_ID or parent_id not in node_lookup:
            root_nodes.append(build_node(node_id))
    return tuple(root_nodes)


def build_property_items(node_details: dict[str, str] | None) -> tuple[PropertyItem, ...]:
    if not node_details:
        return (
            PropertyItem("Selection", "No object selected"),
            PropertyItem("Hint", "Run model-tree sync and choose a node.", "State"),
        )

    properties: list[PropertyItem] = [
        PropertyItem("Object Name", node_details.get("object_name", "")),
        PropertyItem("Object Type", node_details.get("object_type", "unknown")),
        PropertyItem("Node Kind", node_details.get("node_kind", "object"), "Hierarchy"),
        PropertyItem("Node Id", node_details.get("node_id", ""), "Hierarchy"),
        PropertyItem("Parent Id", node_details.get("parent_id", ROOT_NODE_ID), "Hierarchy"),
    ]

    detail = node_details.get("detail", "")
    if detail:
        properties.append(PropertyItem("Detail", detail, "Summary"))

    bbox_keys = ("xmin", "xmax", "ymin", "ymax", "zmin", "zmax")
    if all(node_details.get(key, "") for key in bbox_keys):
        unit = node_details.get("length_unit", "")
        suffix = f" {unit}" if unit else ""
        properties.extend(
            [
                PropertyItem("X Range", f"{node_details.get('xmin', '')} .. {node_details.get('xmax', '')}{suffix}", "Bounds"),
                PropertyItem("Y Range", f"{node_details.get('ymin', '')} .. {node_details.get('ymax', '')}{suffix}", "Bounds"),
                PropertyItem("Z Range", f"{node_details.get('zmin', '')} .. {node_details.get('zmax', '')}{suffix}", "Bounds"),
            ]
        )
    return tuple(properties)


def _extract_render_blocks(node_lookup: dict[str, dict[str, str]]) -> tuple[tuple[RenderBlock, ...], str]:
    blocks: list[RenderBlock] = []
    render_unit = ""
    for node_id, row in node_lookup.items():
        if row.get("node_kind") != "object" or row.get("object_type") != "block":
            continue
        try:
            block = RenderBlock(
                node_id=node_id,
                object_name=row.get("object_name", node_id),
                object_type=row.get("object_type", "block"),
                length_unit=row.get("length_unit", ""),
                xmin=float(row.get("xmin", "")),
                xmax=float(row.get("xmax", "")),
                ymin=float(row.get("ymin", "")),
                ymax=float(row.get("ymax", "")),
                zmin=float(row.get("zmin", "")),
                zmax=float(row.get("zmax", "")),
            )
        except ValueError:
            continue
        if block.xmax < block.xmin or block.ymax < block.ymin or block.zmax < block.zmin:
            continue
        if block.length_unit and not render_unit:
            render_unit = block.length_unit
        blocks.append(block)
    return tuple(blocks), render_unit


def apply_project_connection(document: WorkbenchDocument, project_input_path: str, project_dir: str) -> WorkbenchDocument:
    project_name = Path(project_input_path).stem if Path(project_input_path).suffix else Path(project_dir).name
    connected = replace(
        document,
        project_name=project_name or "Icepak Project",
        project_path=project_input_path,
    )
    return update_job(connected, "scan-tree", status="idle", detail="Ready to sync model tree")


def apply_model_tree_scan(document: WorkbenchDocument, scan_result: ModelTreeScanResult) -> WorkbenchDocument:
    node_lookup = _row_maps(scan_result.columns, scan_result.rows)
    model_tree = _build_tree(node_lookup)
    render_blocks, render_unit = _extract_render_blocks(node_lookup)
    selected_node_id = document.selected_node_id if document.selected_node_id in node_lookup else ""
    if not selected_node_id and model_tree:
        selected_node_id = model_tree[0].node_id

    updated = replace(
        document,
        project_path=scan_result.project_input_path,
        project_name=Path(scan_result.project_input_path).stem or Path(scan_result.project_dir).name,
        model_tree=model_tree,
        selected_node_id=selected_node_id,
        properties=build_property_items(node_lookup.get(selected_node_id)),
        node_details=node_lookup,
        last_scan_command=scan_result.command,
        render_blocks=render_blocks,
        render_unit=render_unit,
    )
    updated = update_job(
        updated,
        "scan-tree",
        status="completed",
        detail=f"Loaded {len(node_lookup)} nodes from Icepak",
    )
    updated.jobs = [
        replace(job, command=scan_result.command) if job.key == "scan-tree" else job
        for job in updated.jobs
    ]
    return updated


def select_node(document: WorkbenchDocument, node_id: str) -> WorkbenchDocument:
    return replace(
        document,
        selected_node_id=node_id,
        properties=build_property_items(document.node_details.get(node_id)),
    )


def append_log(document: WorkbenchDocument, message: str) -> WorkbenchDocument:
    document.logs.append(message)
    return document


def update_job(document: WorkbenchDocument, key: str, *, status: str, detail: str) -> WorkbenchDocument:
    updated: list[BackendJob] = []
    for job in document.jobs:
        if job.key == key:
            updated.append(replace(job, status=status, detail=detail))
        else:
            updated.append(job)
    document.jobs = updated
    return document