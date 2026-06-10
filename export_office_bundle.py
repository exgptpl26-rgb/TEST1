from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.export_settings import get_export_default_output_dir

VALID_FORMATS = ("xlsx", "csv", "docx", "png")
DEFAULT_FORMATS = ("xlsx", "csv", "docx", "png")


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a multi-format office export bundle from the canonical workbook."
    )
    parser.add_argument(
        "--formats",
        default="xlsx",
        help=(
            "Comma-separated formats or extensions: "
            "xlsx,csv,docx,png or .xlsx,.csv,.docx,.png. "
            "Use 'all' only when explicitly requested."
        ),
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Output folder for user-facing exports. Empty = use config/export/export_user_config.json.",
    )
    parser.add_argument(
        "--python-path",
        default=sys.executable,
        help="Python executable used for the workbook/data pipeline.",
    )
    parser.add_argument(
        "--node-path",
        default="node",
        help="Node executable used for the canonical xlsx builder.",
    )
    parser.add_argument(
        "--export-mode",
        choices=["new", "append"],
        default="append",
        help="Workbook export mode passed to the canonical xlsx exporter.",
    )
    parser.add_argument(
        "--run-ref",
        default="",
        help="Optional run_ref for new-mode exports.",
    )
    parser.add_argument(
        "--output-name",
        default="",
        help="Optional explicit xlsx file name.",
    )
    return parser.parse_args()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def parse_formats(value: str) -> list[str]:
    token = normalize_text(value).lower()
    if not token or token == "all":
        return list(DEFAULT_FORMATS)
    formats = [item.strip().lower().lstrip(".") for item in token.split(",") if item.strip()]
    invalid = [item for item in formats if item not in VALID_FORMATS]
    if invalid:
        raise ValueError(f"Unsupported formats: {', '.join(invalid)}")
    ordered: list[str] = []
    for item in formats:
        if item not in ordered:
            ordered.append(item)
    return ordered


def safe_slug(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
    return cleaned or "sheet"


def stringify_cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return str(value)


def run_canonical_xlsx_export(
    *,
    project_root: Path,
    node_path: str,
    python_path: str,
    output_dir: Path,
    export_mode: str,
    run_ref: str,
    output_name: str,
) -> dict[str, Any]:
    command = [
        node_path,
        "export_enterprise_only_workbook.mjs",
        "--python-path",
        python_path,
        "--output-dir",
        str(output_dir),
        "--export-mode",
        export_mode,
    ]
    if run_ref:
        command.extend(["--run-ref", run_ref])
    if output_name:
        command.extend(["--output-name", output_name])
    try:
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
    except subprocess.CalledProcessError as node_error:
        return run_python_fallback_xlsx_export(
            project_root=project_root,
            python_path=python_path,
            output_dir=output_dir,
            export_mode=export_mode,
            run_ref=run_ref,
            output_name=output_name,
            node_error=node_error,
        )


def _truncate_error_text(value: str, limit: int = 360) -> str:
    text = normalize_text(value or "")
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."


def summarize_node_fallback_reason(value: str) -> str:
    text = value or ""
    if "ERR_MODULE_NOT_FOUND" in text and "@oai/artifact-tool" in text:
        return "Node canonical builder missing @oai/artifact-tool; switched to Python fallback builder."
    return _truncate_error_text(text)


def run_python_fallback_xlsx_export(
    *,
    project_root: Path,
    python_path: str,
    output_dir: Path,
    export_mode: str,
    run_ref: str,
    output_name: str,
    node_error: subprocess.CalledProcessError,
) -> dict[str, Any]:
    command = [
        python_path,
        "export_enterprise_only_workbook_fallback.py",
        "--python-path",
        python_path,
        "--output-dir",
        str(output_dir),
        "--export-mode",
        export_mode,
    ]
    if run_ref:
        command.extend(["--run-ref", run_ref])
    if output_name:
        command.extend(["--output-name", output_name])

    try:
        result = subprocess.run(
            command,
            cwd=project_root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
    except subprocess.CalledProcessError as fallback_error:
        node_stderr = _truncate_error_text(node_error.stderr or node_error.stdout or "")
        fallback_stderr = _truncate_error_text(
            fallback_error.stderr or fallback_error.stdout or ""
        )
        raise RuntimeError(
            "Canonical xlsx export failed on both Node builder and Python fallback. "
            f"Node error: {node_stderr} | Fallback error: {fallback_stderr}"
        ) from fallback_error

    payload = json.loads(result.stdout)
    payload["fallback_used"] = True
    payload["fallback_reason"] = summarize_node_fallback_reason(
        node_error.stderr or node_error.stdout or ""
    )
    return payload


def reset_output_dir(output_dir: Path) -> None:
    if output_dir.exists():
        for child in output_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    output_dir.mkdir(parents=True, exist_ok=True)


def export_csv_bundle(xlsx_path: Path) -> dict[str, Any]:
    csv_dir = xlsx_path.with_name(f"{xlsx_path.stem}-csv")
    reset_output_dir(csv_dir)
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    exported_files: list[str] = []
    try:
        for sheet_index, worksheet in enumerate(workbook.worksheets, start=1):
            file_name = f"{sheet_index:02d}-{safe_slug(worksheet.title)}.csv"
            csv_path = csv_dir / file_name
            with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                for row in worksheet.iter_rows(values_only=True):
                    writer.writerow([stringify_cell(cell) for cell in row])
            exported_files.append(str(csv_path))
    finally:
        workbook.close()
    return {"format": "csv", "output_dir": str(csv_dir), "files": exported_files}


def export_docx_bundle(xlsx_path: Path) -> dict[str, Any]:
    from docx import Document
    from docx.enum.section import WD_ORIENT

    docx_path = xlsx_path.with_suffix(".docx")
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    document = Document()
    section = document.sections[-1]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = section.page_height, section.page_width
    document.add_heading(xlsx_path.stem, level=0)
    document.add_paragraph("Generated from the canonical enterprise workbook export.")

    try:
        for sheet_index, worksheet in enumerate(workbook.worksheets, start=1):
            document.add_heading(f"{sheet_index:02d}. {worksheet.title}", level=1)
            rows = list(worksheet.iter_rows(values_only=True))
            if not rows:
                document.add_paragraph("No rows.")
                continue
            table = document.add_table(rows=1, cols=len(rows[0]), style="Table Grid")
            header_cells = table.rows[0].cells
            for col_index, value in enumerate(rows[0]):
                header_cells[col_index].text = stringify_cell(value)
            for row_values in rows[1:]:
                doc_row = table.add_row().cells
                for col_index, value in enumerate(row_values):
                    doc_row[col_index].text = stringify_cell(value)
            if sheet_index != len(workbook.worksheets):
                document.add_page_break()
    finally:
        workbook.close()

    document.save(docx_path)
    return {"format": "docx", "output_path": str(docx_path)}


def wrap_cell_text(value: str, width: int) -> list[str]:
    if not value:
        return [""]
    wrapped: list[str] = []
    for block in value.splitlines() or [""]:
        block = block or ""
        wrapped.extend(textwrap.wrap(block, width=width) or [""])
    return wrapped or [""]


def render_sheet_page_to_png(rows: list[list[str]], output_path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default()
    line_height = font.getbbox("Ag")[3] - font.getbbox("Ag")[1]
    padding_x = 8
    padding_y = 6
    column_wraps: list[int] = []

    max_columns = max((len(row) for row in rows), default=1)
    normalized_rows = [row + [""] * (max_columns - len(row)) for row in rows]

    for column_index in range(max_columns):
        longest = max(
            (
                max(
                    (len(part) for part in stringify_cell(row[column_index]).splitlines()),
                    default=0,
                )
                for row in normalized_rows
            ),
            default=0,
        )
        column_wraps.append(min(max(longest, 8), 28))

    wrapped_rows: list[list[list[str]]] = []
    row_heights: list[int] = []
    column_widths: list[int] = [0] * max_columns

    for row_index, row in enumerate(normalized_rows):
        wrapped_cells: list[list[str]] = []
        max_lines = 1
        for column_index, value in enumerate(row):
            wrapped_lines = wrap_cell_text(stringify_cell(value), column_wraps[column_index])
            wrapped_cells.append(wrapped_lines)
            max_lines = max(max_lines, len(wrapped_lines))
            visible_width = max((len(line) for line in wrapped_lines), default=0)
            column_widths[column_index] = max(
                column_widths[column_index],
                visible_width * 7 + (padding_x * 2),
            )
        wrapped_rows.append(wrapped_cells)
        row_heights.append(max_lines * line_height + (padding_y * 2))

    image_width = sum(column_widths) + 1
    image_height = sum(row_heights) + 1
    image = Image.new("RGB", (image_width, image_height), "white")
    draw = ImageDraw.Draw(image)

    current_y = 0
    for row_index, wrapped_cells in enumerate(wrapped_rows):
        current_x = 0
        row_fill = (
            (54, 95, 145)
            if row_index == 0
            else ((247, 251, 255) if row_index % 2 else (255, 249, 240))
        )
        text_fill = "white" if row_index == 0 else "black"
        for column_index, wrapped_lines in enumerate(wrapped_cells):
            cell_width = column_widths[column_index]
            cell_height = row_heights[row_index]
            draw.rectangle(
                [current_x, current_y, current_x + cell_width, current_y + cell_height],
                fill=row_fill,
                outline="#D1D5DB",
                width=1,
            )
            for line_index, line in enumerate(wrapped_lines):
                draw.text(
                    (current_x + padding_x, current_y + padding_y + (line_index * line_height)),
                    line,
                    fill=text_fill,
                    font=font,
                )
            current_x += cell_width
        current_y += row_heights[row_index]

    image.save(output_path)


def export_png_bundle(xlsx_path: Path) -> dict[str, Any]:
    png_dir = xlsx_path.with_name(f"{xlsx_path.stem}-png")
    reset_output_dir(png_dir)
    workbook = load_workbook(xlsx_path, read_only=True, data_only=True)
    exported_files: list[str] = []
    page_size = 25
    try:
        for sheet_index, worksheet in enumerate(workbook.worksheets, start=1):
            rows = [
                [stringify_cell(cell) for cell in row]
                for row in worksheet.iter_rows(values_only=True)
            ]
            if not rows:
                rows = [["No data"]]
            header = rows[0]
            data_rows = rows[1:]
            page_number = 1
            for offset in range(0, max(len(data_rows), 1), page_size):
                chunk = data_rows[offset : offset + page_size] if data_rows else []
                page_rows = [header] + chunk
                png_path = png_dir / (
                    f"{sheet_index:02d}-{safe_slug(worksheet.title)}-{page_number:02d}.png"
                )
                render_sheet_page_to_png(page_rows, png_path)
                exported_files.append(str(png_path))
                page_number += 1
                if not data_rows:
                    break
    finally:
        workbook.close()
    return {"format": "png", "output_dir": str(png_dir), "files": exported_files}


def main() -> int:
    configure_stdout()
    args = parse_args()
    project_root = Path(__file__).resolve().parent
    configured_output_dir = get_export_default_output_dir(project_root=project_root)
    if args.output_dir.strip():
        output_dir = Path(args.output_dir)
        if not output_dir.is_absolute():
            output_dir = (project_root / output_dir).resolve()
        else:
            output_dir = output_dir.resolve()
    else:
        output_dir = configured_output_dir
    requested_formats = parse_formats(args.formats)

    xlsx_result = run_canonical_xlsx_export(
        project_root=project_root,
        node_path=args.node_path,
        python_path=args.python_path,
        output_dir=output_dir,
        export_mode=args.export_mode,
        run_ref=args.run_ref,
        output_name=args.output_name,
    )
    xlsx_path = Path(xlsx_result["output_path"]).resolve()
    keep_user_facing_xlsx = "xlsx" in requested_formats

    generated: list[dict[str, Any]] = []
    if keep_user_facing_xlsx:
        generated.append({"format": "xlsx", "output_path": str(xlsx_path)})
    if "csv" in requested_formats:
        generated.append(export_csv_bundle(xlsx_path))
    if "docx" in requested_formats:
        generated.append(export_docx_bundle(xlsx_path))
    if "png" in requested_formats:
        generated.append(export_png_bundle(xlsx_path))
    if not keep_user_facing_xlsx and xlsx_path.exists():
        xlsx_path.unlink()

    result = {
        "requested_formats": requested_formats,
        "base_xlsx": xlsx_result,
        "base_xlsx_retained": keep_user_facing_xlsx,
        "generated": generated,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
