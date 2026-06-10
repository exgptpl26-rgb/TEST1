from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from config.export_settings import load_export_user_config

ENTERPRISE_OVERVIEW_SHEET = "01_Ho_so_doanh_nghiep"
SEARCH_SHEET_NAME = "00_Tim_kiem"
DEFAULT_OUTPUT_NAME = "phase-3-enterprise-data-grouped.xlsx"
DEFAULT_NAMING = {
    "append_workbook_name": "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
    "new_workbook_name_with_run_ref": "{date_prefix}.phase-3-enterprise-data-grouped-{run_ref}.xlsx",
    "new_workbook_name_without_run_ref": "{date_prefix}.phase-3-enterprise-data-grouped.xlsx",
}


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    project_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="Python fallback exporter for enterprise workbook when Node artifact runtime is unavailable."
    )
    parser.add_argument(
        "--db-path",
        default=str(project_root / "data" / "business_violation.sqlite"),
        help="Path to SQLite database.",
    )
    parser.add_argument(
        "--data-script",
        default=str(project_root / "export_enterprise_only_data.py"),
        help="Path to Python data extraction script.",
    )
    parser.add_argument(
        "--filter-script",
        default=str(project_root / "apply_excel_filters.py"),
        help="Path to Python post-filter formatter script.",
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Output directory for .xlsx export.",
    )
    parser.add_argument(
        "--python-path",
        default=sys.executable,
        help="Python executable for subprocess data/filter stages.",
    )
    parser.add_argument(
        "--run-ref",
        default="",
        help="Optional run_ref to export in new-mode.",
    )
    parser.add_argument(
        "--export-mode",
        choices=["new", "append"],
        default="append",
        help="Export mode: append or new.",
    )
    parser.add_argument(
        "--output-name",
        default="",
        help="Optional explicit output workbook name.",
    )
    return parser.parse_args()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def normalize_key(value: str) -> str:
    lowered = normalize_text(value).lower().replace("đ", "d")
    ascii_folded = (
        unicodedata.normalize("NFKD", lowered).encode("ascii", "ignore").decode("ascii")
    )
    return re.sub(r"[^a-z0-9]+", "", ascii_folded)


def compact_cell_value(value: Any) -> str:
    return normalize_text(str(value if value is not None else ""))


def truncate_text(value: str, max_chars: int) -> str:
    if not max_chars or len(value) <= max_chars:
        return value
    return f"{value[: max(max_chars - 3, 0)].rstrip()}..."


def current_date_prefix() -> str:
    return datetime.now().strftime("%d.%m.%y")


def timestamp_tag() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def render_name_pattern(pattern: str, *, date_prefix: str, run_ref: str) -> str:
    return (
        str(pattern or "")
        .replace("{date_prefix}", date_prefix)
        .replace("{run_ref}", run_ref or "")
    )


def make_output_name(
    export_config: dict[str, Any],
    *,
    run_ref: str,
    explicit_name: str,
    export_mode: str,
) -> str:
    explicit = normalize_text(explicit_name)
    if explicit:
        return explicit
    naming = dict(export_config.get("naming", {}))
    naming = {**DEFAULT_NAMING, **naming}
    prefix = current_date_prefix()
    if export_mode == "append":
        pattern = naming.get("append_workbook_name", DEFAULT_NAMING["append_workbook_name"])
        return render_name_pattern(pattern, date_prefix=prefix, run_ref=run_ref) or DEFAULT_OUTPUT_NAME
    if run_ref:
        pattern = naming.get(
            "new_workbook_name_with_run_ref",
            DEFAULT_NAMING["new_workbook_name_with_run_ref"],
        )
        return render_name_pattern(pattern, date_prefix=prefix, run_ref=run_ref) or DEFAULT_OUTPUT_NAME
    pattern = naming.get(
        "new_workbook_name_without_run_ref",
        DEFAULT_NAMING["new_workbook_name_without_run_ref"],
    )
    return render_name_pattern(pattern, date_prefix=prefix, run_ref=run_ref) or DEFAULT_OUTPUT_NAME


def with_name_suffix(file_path: Path, suffix: str) -> Path:
    return file_path.with_name(f"{file_path.stem}-{suffix}{file_path.suffix}")


def resolve_output_path(*, output_dir: Path, output_name: str, export_mode: str) -> tuple[Path, Path]:
    requested_path = (output_dir / output_name).resolve()
    if export_mode != "new":
        return requested_path, requested_path
    if not requested_path.exists():
        return requested_path, requested_path
    return requested_path, with_name_suffix(requested_path, f"new-{timestamp_tag()}")


def save_workbook_file(workbook: Workbook, output_path: Path, export_mode: str) -> Path:
    try:
        workbook.save(output_path)
        return output_path
    except OSError as error:
        # Handle common OneDrive busy/lock states.
        if "Permission denied" not in str(error) and "being used by another process" not in str(error):
            raise
    fallback_path = with_name_suffix(output_path, f"{export_mode}-{timestamp_tag()}")
    workbook.save(fallback_path)
    return fallback_path


def load_export_data(
    *,
    python_path: str,
    data_script: Path,
    db_path: Path,
    run_ref: str,
    export_mode: str,
    project_root: Path,
) -> dict[str, Any]:
    command = [
        python_path,
        str(data_script),
        "--db-path",
        str(db_path),
        "--export-mode",
        export_mode,
    ]
    if run_ref:
        command.extend(["--run-ref", run_ref])
    result = subprocess.run(
        command,
        cwd=project_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return json.loads(result.stdout)


def apply_workbook_filters(
    *,
    python_path: str,
    filter_script: Path,
    xlsx_path: Path,
    project_root: Path,
) -> dict[str, Any]:
    result = subprocess.run(
        [python_path, str(filter_script), "--xlsx-path", str(xlsx_path)],
        cwd=project_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return json.loads(result.stdout)


def build_header_layout(sheet_name: str, columns: list[str]) -> dict[str, Any]:
    if sheet_name != ENTERPRISE_OVERVIEW_SHEET or len(columns) < 5:
        return {
            "header_rows": [columns],
            "header_row_count": 1,
            "data_start_row": 2,
            "visible_header_row": columns,
        }

    profile_columns = columns[5:]
    return {
        "header_rows": [
            [
                columns[0],
                columns[1],
                "Theo dõi chi tiết (Detailed review)",
                "",
                "",
                "Thông tin doanh nghiệp (Enterprise profile)",
                *[""] * max(len(profile_columns) - 1, 0),
            ],
            [
                columns[0],
                "Tổng quan (Summary)",
                "Warning",
                "Violation",
                "Revocation",
                *profile_columns,
            ],
        ],
        "header_row_count": 2,
        "data_start_row": 3,
        "visible_header_row": [
            columns[0],
            "Tổng quan (Summary)",
            "Warning",
            "Violation",
            "Revocation",
            *profile_columns,
        ],
    }


def find_row_value_by_header(row: dict[str, Any], columns: list[str], matchers: list[Any]) -> str:
    for column in columns:
        key = normalize_key(column)
        if any(matcher(key) for matcher in matchers):
            value = compact_cell_value(row.get(column))
            if value:
                return value
    return ""


def build_search_text(row: dict[str, Any], columns: list[str], max_chars: int) -> str:
    parts: list[str] = []
    for column in columns:
        value = compact_cell_value(row.get(column))
        if value:
            parts.append(f"{compact_cell_value(column)}: {value}")
    return truncate_text(" | ".join(parts), max_chars)


def build_search_index_sheet_spec(
    sheet_specs: list[dict[str, Any]], export_config: dict[str, Any]
) -> dict[str, Any] | None:
    if export_config.get("excel", {}).get("include_search_index") is False:
        return None

    max_chars = int(export_config.get("excel", {}).get("search_index_max_text_chars", 600) or 600)
    columns = [
        "STT",
        "Ma so doanh nghiep (Enterprise registration code)",
        "Ten doanh nghiep (Enterprise name)",
        "Trang thai/Tinh trang (Status)",
        "Sheet nguon (Source sheet)",
        "Dong nguon (Source row)",
        "Mo dong nguon (Open source row)",
        "Noi dung tim kiem (Search text)",
    ]
    rows: list[dict[str, Any]] = []

    for sheet_spec in sheet_specs:
        sheet_name = str(sheet_spec.get("sheet_name", ""))
        if not sheet_name or sheet_name == SEARCH_SHEET_NAME:
            continue
        source_columns = list(sheet_spec.get("columns", []))
        source_rows = list(sheet_spec.get("rows", []))
        header_layout = build_header_layout(sheet_name, source_columns)
        for row_index, row in enumerate(source_rows):
            source_row_number = int(header_layout["data_start_row"]) + row_index
            msdn = find_row_value_by_header(
                row,
                source_columns,
                [
                    lambda key: "masodoanhnghiep" in key,
                    lambda key: "enterpriseregistrationcode" in key,
                ],
            )
            enterprise_name = find_row_value_by_header(
                row,
                source_columns,
                [
                    lambda key: "tendoanhnghiep" in key and "viettat" not in key,
                    lambda key: "enterprisename" in key and "shortname" not in key,
                ],
            )
            status = find_row_value_by_header(
                row,
                source_columns,
                [
                    lambda key: "trangthai" in key,
                    lambda key: "tinhtrang" in key,
                    lambda key: "status" in key,
                ],
            )
            search_text = build_search_text(row, source_columns, max_chars)
            if not search_text and not msdn and not enterprise_name and not status:
                continue
            rows.append(
                {
                    columns[0]: str(len(rows) + 1),
                    columns[1]: msdn,
                    columns[2]: enterprise_name,
                    columns[3]: status,
                    columns[4]: sheet_name,
                    columns[5]: str(source_row_number),
                    columns[6]: "Open",
                    columns[7]: search_text,
                }
            )

    return {"sheet_name": SEARCH_SHEET_NAME, "columns": columns, "rows": rows}


def apply_sheet_formatting(
    worksheet,
    *,
    header_row_count: int,
    column_count: int,
    row_count: int,
    font_family: str,
    font_size: int,
) -> None:
    header_fill_primary = PatternFill(fill_type="solid", fgColor="365F91")
    header_fill_secondary = PatternFill(fill_type="solid", fgColor="4F81BD")
    header_font = Font(name=font_family, size=font_size, bold=True, color="FFFFFF")
    body_font = Font(name=font_family, size=font_size, color="000000")
    thin_border = Border(
        left=Side(style="thin", color="D1D5DB"),
        right=Side(style="thin", color="D1D5DB"),
        top=Side(style="thin", color="D1D5DB"),
        bottom=Side(style="thin", color="D1D5DB"),
    )

    for row_idx in range(1, row_count + 1):
        for col_idx in range(1, column_count + 1):
            cell = worksheet.cell(row_idx, col_idx)
            if row_idx <= header_row_count:
                cell.fill = header_fill_primary if row_idx == 1 else header_fill_secondary
                cell.font = header_font
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                    wrap_text=True,
                )
            else:
                cell.font = body_font
                cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = thin_border


def build_workbook(
    sheet_specs: list[dict[str, Any]],
    *,
    font_family: str,
    font_size: int,
) -> Workbook:
    workbook = Workbook()
    workbook.remove(workbook.active)
    for sheet_spec in sheet_specs:
        sheet_name = str(sheet_spec.get("sheet_name", "")) or "Sheet"
        columns = list(sheet_spec.get("columns", []))
        data_rows = list(sheet_spec.get("rows", []))
        header_layout = build_header_layout(sheet_name, columns)
        worksheet = workbook.create_sheet(title=sheet_name)

        matrix: list[list[Any]] = []
        matrix.extend(header_layout["header_rows"])
        for row in data_rows:
            matrix.append([row.get(column, "") for column in columns])

        for matrix_row in matrix:
            worksheet.append(matrix_row)

        if sheet_name == ENTERPRISE_OVERVIEW_SHEET and columns and len(columns) >= 5:
            worksheet.merge_cells(start_row=1, start_column=3, end_row=1, end_column=5)
            if len(columns) >= 6:
                worksheet.merge_cells(
                    start_row=1,
                    start_column=6,
                    end_row=1,
                    end_column=len(columns),
                )

        apply_sheet_formatting(
            worksheet,
            header_row_count=int(header_layout["header_row_count"]),
            column_count=max(len(columns), 1),
            row_count=max(len(matrix), 1),
            font_family=font_family,
            font_size=font_size,
        )
    return workbook


def main() -> int:
    configure_stdout()
    args = parse_args()
    project_root = Path(__file__).resolve().parent
    export_config = load_export_user_config()

    configured_output_dir = str(
        export_config.get("paths", {}).get("default_output_dir", "export_files") or "export_files"
    ).strip()
    if args.output_dir.strip():
        output_dir = Path(args.output_dir)
    else:
        output_dir = Path(configured_output_dir)
    if not output_dir.is_absolute():
        output_dir = (project_root / output_dir).resolve()
    else:
        output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    export_data = load_export_data(
        python_path=args.python_path,
        data_script=Path(args.data_script),
        db_path=Path(args.db_path),
        run_ref=args.run_ref,
        export_mode=args.export_mode,
        project_root=project_root,
    )

    source_sheet_specs = list(export_data.get("sheets", []))
    search_sheet_spec = build_search_index_sheet_spec(source_sheet_specs, export_config)
    sheet_specs = [search_sheet_spec, *source_sheet_specs] if search_sheet_spec else source_sheet_specs

    font_family = str(export_config.get("excel", {}).get("uniform_font_family", "Calibri") or "Calibri")
    raw_font_size = export_config.get("excel", {}).get("uniform_font_size", 9)
    try:
        font_size = int(float(raw_font_size))
    except (TypeError, ValueError):
        font_size = 9
    font_size = max(font_size, 6)

    workbook = build_workbook(sheet_specs, font_family=font_family, font_size=font_size)
    output_mode = str(export_data.get("export_mode", args.export_mode) or args.export_mode)
    output_name = make_output_name(
        export_config,
        run_ref=str(export_data.get("run_ref", "") or args.run_ref),
        explicit_name=args.output_name,
        export_mode=output_mode,
    )
    requested_path, output_path = resolve_output_path(
        output_dir=output_dir,
        output_name=output_name,
        export_mode=output_mode,
    )
    saved_path = save_workbook_file(workbook, output_path, output_mode)

    filter_summary = apply_workbook_filters(
        python_path=args.python_path,
        filter_script=Path(args.filter_script),
        xlsx_path=saved_path,
        project_root=project_root,
    )

    result = {
        "output_path": str(saved_path),
        "requested_output_path": str(requested_path),
        "run_ref": export_data.get("run_ref"),
        "export_mode": output_mode,
        "source_scope": export_data.get("source_scope"),
        "company_count": export_data.get("company_count"),
        "source_sheet_count": export_data.get("sheet_count"),
        "sheet_count": len(sheet_specs),
        "sheet_names": [str(sheet.get("sheet_name", "")) for sheet in sheet_specs],
        "filter_summary": filter_summary,
        "verification": {
            "preview": "python_fallback_builder",
            "renderedSheets": [str(sheet.get("sheet_name", "")) for sheet in sheet_specs],
        },
        "builder": "python_fallback",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
