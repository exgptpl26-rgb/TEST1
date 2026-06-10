"""Validate the master workbook as a clean control/reporting data source."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from config.input_settings import master_workbook_path

RUN_DIR_ROOT = Path("runtime") / "master_workbook_quality"
REQUIRED_SHEETS = {
    "00_DASHBOARD",
    "00_NAV",
    "01_QUEUE",
    "02_TEXT_INPUTS",
    "03_UPLOAD_FILES",
    "04_REVIEW_GATES",
    "06_SQLITE_LINKS",
    "07_TRACELOG_VIEW",
    "08_DA_XU_LY",
}

VALID_OPERATIONS = {
    "",
    "SCRAPE_ONLY",
    "MIXED_REVIEW",
    "ADD_WR",
    "ADD_VIO",
    "ADD_REVO",
    "DEL_WR",
    "DEL_VIO",
    "DEL_REVO",
}


def clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def is_formula(value: Any) -> bool:
    return isinstance(value, str) and value.startswith("=")


def headers(ws) -> dict[str, int]:
    return {
        clean(ws.cell(1, col).value): col
        for col in range(1, ws.max_column + 1)
        if clean(ws.cell(1, col).value)
    }


def row_value(ws, row: int, header_map: dict[str, int], header: str) -> str:
    col = header_map.get(header)
    if not col:
        return ""
    return clean(ws.cell(row, col).value)


def add_issue(
    issues: list[dict[str, Any]], severity: str, sheet: str, row: int, field: str, message: str
) -> None:
    issues.append(
        {
            "severity": severity,
            "sheet": sheet,
            "row": row,
            "field": field,
            "message": message,
        }
    )


def validate_required_sheets(wb, issues: list[dict[str, Any]]) -> None:
    missing = sorted(REQUIRED_SHEETS.difference(wb.sheetnames))
    for sheet in missing:
        add_issue(issues, "ERROR", "WORKBOOK", 0, "sheet", f"Missing required sheet: {sheet}")


def validate_queue(wb, issues: list[dict[str, Any]]) -> None:
    if "01_QUEUE" not in wb.sheetnames:
        return
    ws = wb["01_QUEUE"]
    h = headers(ws)
    required = [
        "Mã tham chiếu thao tác (Action Ref)",
        "Mã số DN (MSDN)",
        "Nghiệp vụ (Operation)",
        "Trạng thái batch (Batch status)",
    ]
    for header in required:
        if header not in h:
            add_issue(issues, "ERROR", "01_QUEUE", 1, header, "Missing required header")
    action_refs = []
    for row in range(2, ws.max_row + 1):
        action_ref = row_value(ws, row, h, "Mã tham chiếu thao tác (Action Ref)")
        msdn = row_value(ws, row, h, "Mã số DN (MSDN)")
        operation = row_value(ws, row, h, "Nghiệp vụ (Operation)")
        if not any(clean(ws.cell(row, col).value) for col in range(1, min(ws.max_column, 12) + 1)):
            continue
        if action_ref:
            action_refs.append(action_ref)
        if operation and operation not in VALID_OPERATIONS:
            add_issue(
                issues, "ERROR", "01_QUEUE", row, "Operation", f"Unknown operation: {operation}"
            )
        if operation and operation != "SCRAPE_ONLY" and not action_ref:
            add_issue(
                issues, "ERROR", "01_QUEUE", row, "Action Ref", "Action row missing Action Ref"
            )
        if action_ref and not msdn:
            add_issue(issues, "ERROR", "01_QUEUE", row, "MSDN", "Action row missing MSDN")
    for action_ref, count in Counter(action_refs).items():
        if count > 1:
            add_issue(
                issues, "ERROR", "01_QUEUE", 0, "Action Ref", f"Duplicate Action Ref: {action_ref}"
            )


def validate_text_inputs(wb, issues: list[dict[str, Any]]) -> None:
    if "02_TEXT_INPUTS" not in wb.sheetnames:
        return
    ws = wb["02_TEXT_INPUTS"]
    h = headers(ws)
    action_refs = []
    for row in range(2, ws.max_row + 1):
        action_ref = row_value(ws, row, h, "Mã tham chiếu thao tác (Action Ref)")
        operation = row_value(ws, row, h, "Nghiệp vụ (Operation)")
        if not action_ref and not operation:
            continue
        if action_ref:
            action_refs.append(action_ref)
        if operation and operation not in VALID_OPERATIONS:
            add_issue(
                issues,
                "ERROR",
                "02_TEXT_INPUTS",
                row,
                "Operation",
                f"Unknown operation: {operation}",
            )
        if operation == "ADD_VIO":
            wr_values = [
                row_value(ws, row, h, header)
                for header in h
                if (header.startswith("WR_") or " WR " in header or "(WR " in header)
                and "Số ngày" not in header
                and not is_formula(ws.cell(row, h[header]).value)
            ]
            if any(wr_values):
                add_issue(
                    issues, "WARN", "02_TEXT_INPUTS", row, "WR fields", "ADD_VIO row has WR values"
                )
        if operation == "ADD_WR":
            vio_values = [
                row_value(ws, row, h, header)
                for header in h
                if (header.startswith("VIO_") or " VIO " in header or "(VIO " in header)
                and "Số ngày" not in header
                and not is_formula(ws.cell(row, h[header]).value)
            ]
            if any(vio_values):
                add_issue(
                    issues, "WARN", "02_TEXT_INPUTS", row, "VIO fields", "ADD_WR row has VIO values"
                )
    for action_ref, count in Counter(action_refs).items():
        if count > 1:
            add_issue(
                issues,
                "ERROR",
                "02_TEXT_INPUTS",
                0,
                "Action Ref",
                f"Duplicate Action Ref: {action_ref}",
            )


def write_outputs(issues: list[dict[str, Any]]) -> Path:
    run_dir = RUN_DIR_ROOT / datetime.now().strftime("%Y%m%dT%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    csv_path = run_dir / "quality_issues.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["severity", "sheet", "row", "field", "message"])
        writer.writeheader()
        writer.writerows(issues)
    summary = {
        "issue_count": len(issues),
        "by_severity": dict(Counter(issue["severity"] for issue in issues)),
        "issues_csv": str(csv_path.resolve()),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return run_dir


def main() -> int:
    wb = load_workbook(master_workbook_path(), data_only=False)
    issues: list[dict[str, Any]] = []
    validate_required_sheets(wb, issues)
    validate_queue(wb, issues)
    validate_text_inputs(wb, issues)
    wb.close()
    run_dir = write_outputs(issues)
    print(
        json.dumps(
            {"run_dir": str(run_dir.resolve()), "issue_count": len(issues)},
            ensure_ascii=False,
            indent=2,
        )
    )
    return 1 if any(issue["severity"] == "ERROR" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
