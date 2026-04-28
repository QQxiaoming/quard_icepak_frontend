from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressUpdate:
    mode: str
    value: int = 0
    maximum: int = 100
    message: str = ""


@dataclass(frozen=True)
class TableData:
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    default_export_name: str = "export.csv"


@dataclass(frozen=True)
class ToolExecutionResult:
    exit_code: int
    table_data: TableData | None = None
    report_text: str | None = None