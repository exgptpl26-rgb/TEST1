"""Post-process workbook templates with ADD_VIO date planner formulas.

Rule:
- No macro/VBA.
- Portal date columns remain the official/default fields.
- Planner columns are optional support fields only when user intentionally wants to adjust dates.
- User can fill direct date inputs or day-offset inputs.
- Effective portal date columns are formula-driven and should be read by workers.
- Direct input dates take priority over day offsets.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

INPUT_DATE_FIELDS = (
    "violation_start_date_input",
    "violation_end_date_input",
    "violation_alert_date_input",
)
INPUT_DAY_FIELDS = (
    "violation_term_days_input",
    "violation_alert_offset_days_input",
)
EFFECTIVE_DATE_FIELDS = (
    "violation_start_date",
    "violation_end_date",
    "violation_alert_date",
)
CALC_DAY_FIELDS = (
    "violation_term_days_calc",
    "violation_alert_offset_days_calc",
)

HEADER_COMMENTS = {
    "violation_start_date_input": (
        "Ngay bat dau do user nhap (User input start date).\n"
        "Cot ho tro tuy chinh. Mac dinh van uu tien nhin va dung cot ngay portal."
    ),
    "violation_end_date_input": (
        "Ngay ket thuc do user nhap (User input end date).\n"
        "Cot ho tro tuy chinh. Neu cot nay trong va co so ngay, workbook tu tinh."
    ),
    "violation_alert_date_input": (
        "Ngay canh bao do user nhap (User input alert date).\n"
        "Cot ho tro tuy chinh. Neu cot nay trong va co so ngay canh bao, workbook tu tinh."
    ),
    "violation_term_days_input": (
        "So ngay = ngay ket thuc - ngay bat dau (Term days input).\n"
        "Chi dung khi muon tinh ngay ket thuc tu dong."
    ),
    "violation_alert_offset_days_input": (
        "So ngay = ngay canh bao - ngay bat dau (Alert offset days input).\n"
        "Chi dung khi muon tinh ngay canh bao tu dong."
    ),
    "violation_start_date": (
        "Cot ngay portal chinh thuc/mac dinh (Official portal start date).\n"
        "Worker doc cot nay. Day la cot user nen xem nhu cot chinh."
    ),
    "violation_end_date": (
        "Cot ngay portal chinh thuc/mac dinh (Official portal end date).\n"
        "Worker doc cot nay. Neu user chu dong dung planner thi cot nay se tu cap nhat."
    ),
    "violation_alert_date": (
        "Cot ngay portal chinh thuc/mac dinh (Official portal alert date).\n"
        "Worker doc cot nay. Neu user chu dong dung planner thi cot nay se tu cap nhat."
    ),
    "violation_term_days_calc": (
        "Cot tu tinh = portal end - portal start.\n" "Dung de review so ngay sau khi nhap date."
    ),
    "violation_alert_offset_days_calc": (
        "Cot tu tinh = portal alert - portal start.\n" "Dung de review so ngay sau khi nhap date."
    ),
}

INPUT_FILL = PatternFill("solid", fgColor="FFF8DB")
EFFECTIVE_FILL = PatternFill("solid", fgColor="E8F4FD")
CALC_FILL = PatternFill("solid", fgColor="EEF2FF")


def normalize_header(value: object) -> str:
    text = "" if value is None else str(value).strip()
    return text.split("__", 1)[0].strip()


def build_header_map(sheet) -> dict[str, int]:
    mapping: dict[str, int] = {}
    for col in range(1, sheet.max_column + 1):
        key = normalize_header(sheet.cell(row=1, column=col).value)
        if key:
            mapping[key] = col
    return mapping


def add_comment(cell, text: str) -> None:
    if cell.comment and cell.comment.text == text:
        return
    cell.comment = Comment(text, "Codex")


def apply_sheet(sheet) -> bool:
    header_map = build_header_map(sheet)
    required_fields = (
        *INPUT_DATE_FIELDS,
        *INPUT_DAY_FIELDS,
        *EFFECTIVE_DATE_FIELDS,
        *CALC_DAY_FIELDS,
    )
    if not all(field in header_map for field in required_fields):
        return False

    max_row = max(sheet.max_row, 2)

    date_validation = DataValidation(type="date", allow_blank=True)
    day_validation = DataValidation(
        type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True
    )
    sheet.add_data_validation(date_validation)
    sheet.add_data_validation(day_validation)

    for field in INPUT_DATE_FIELDS:
        col = header_map[field]
        letter = get_column_letter(col)
        sheet.column_dimensions[letter].width = 15
        add_comment(sheet.cell(row=1, column=col), HEADER_COMMENTS[field])
        for row in range(2, max_row + 1):
            cell = sheet.cell(row=row, column=col)
            cell.number_format = "dd/mm/yyyy"
            cell.fill = INPUT_FILL
        date_validation.add(f"{letter}2:{letter}{max_row}")

    for field in INPUT_DAY_FIELDS:
        col = header_map[field]
        letter = get_column_letter(col)
        sheet.column_dimensions[letter].width = 14
        add_comment(sheet.cell(row=1, column=col), HEADER_COMMENTS[field])
        for row in range(2, max_row + 1):
            cell = sheet.cell(row=row, column=col)
            cell.number_format = "0"
            cell.fill = INPUT_FILL
        day_validation.add(f"{letter}2:{letter}{max_row}")

    for field in CALC_DAY_FIELDS:
        col = header_map[field]
        letter = get_column_letter(col)
        sheet.column_dimensions[letter].width = 14
        add_comment(sheet.cell(row=1, column=col), HEADER_COMMENTS[field])
        for row in range(2, max_row + 1):
            cell = sheet.cell(row=row, column=col)
            cell.number_format = "0"
            cell.fill = CALC_FILL

    for field in EFFECTIVE_DATE_FIELDS:
        col = header_map[field]
        letter = get_column_letter(col)
        sheet.column_dimensions[letter].width = 15
        add_comment(sheet.cell(row=1, column=col), HEADER_COMMENTS[field])
        for row in range(2, max_row + 1):
            cell = sheet.cell(row=row, column=col)
            cell.number_format = "dd/mm/yyyy"
            cell.fill = EFFECTIVE_FILL

    start_input_col = get_column_letter(header_map["violation_start_date_input"])
    end_input_col = get_column_letter(header_map["violation_end_date_input"])
    alert_input_col = get_column_letter(header_map["violation_alert_date_input"])
    term_input_col = get_column_letter(header_map["violation_term_days_input"])
    alert_offset_input_col = get_column_letter(header_map["violation_alert_offset_days_input"])
    start_effective_col = get_column_letter(header_map["violation_start_date"])
    end_effective_col = get_column_letter(header_map["violation_end_date"])
    alert_effective_col = get_column_letter(header_map["violation_alert_date"])
    term_calc_col = get_column_letter(header_map["violation_term_days_calc"])
    alert_offset_calc_col = get_column_letter(header_map["violation_alert_offset_days_calc"])

    for row in range(2, max_row + 1):
        sheet[f"{start_effective_col}{row}"] = (
            f'=IF({start_input_col}{row}="","",{start_input_col}{row})'
        )
        sheet[f"{end_effective_col}{row}"] = (
            f'=IF({end_input_col}{row}<>"",{end_input_col}{row},'
            f'IF(AND({start_input_col}{row}<>"",{term_input_col}{row}<>""),'
            f'{start_input_col}{row}+{term_input_col}{row},""))'
        )
        sheet[f"{alert_effective_col}{row}"] = (
            f'=IF({alert_input_col}{row}<>"",{alert_input_col}{row},'
            f'IF(AND({start_input_col}{row}<>"",{alert_offset_input_col}{row}<>""),'
            f'{start_input_col}{row}+{alert_offset_input_col}{row},""))'
        )
        sheet[f"{term_calc_col}{row}"] = (
            f'=IF(AND({start_effective_col}{row}<>"",{end_effective_col}{row}<>""),'
            f'{end_effective_col}{row}-{start_effective_col}{row},"")'
        )
        sheet[f"{alert_offset_calc_col}{row}"] = (
            f'=IF(AND({start_effective_col}{row}<>"",{alert_effective_col}{row}<>""),'
            f'{alert_effective_col}{row}-{start_effective_col}{row},"")'
        )

    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workbook", required=True)
    args = parser.parse_args()

    workbook_path = Path(args.workbook).resolve()
    workbook = load_workbook(workbook_path)
    calculation = getattr(workbook, "calculation", None)
    if calculation is not None:
        calculation.fullCalcOnLoad = True
        calculation.forceFullCalc = True
        calculation.calcMode = "auto"

    touched = []
    for sheet_name in ("INPUT_QUEUE", "10_ADD_VIO"):
        if sheet_name in workbook.sheetnames and apply_sheet(workbook[sheet_name]):
            touched.append(sheet_name)

    workbook.save(workbook_path)
    print({"workbook": str(workbook_path), "updated_sheets": touched})


if __name__ == "__main__":
    main()
