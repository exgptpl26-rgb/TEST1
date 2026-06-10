from __future__ import annotations

import argparse
import json
import re
import textwrap
import unicodedata
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

from config.export_settings import load_export_user_config

ENTERPRISE_SHEET_NAME = "01_Ho_so_doanh_nghiep"
SEARCH_SHEET_NAME = "00_Tim_kiem"
WARNING_SHEET_NAME = "02_Canh_bao_(Warning)"
VIOLATION_SHEET_NAME = "03_Vi_pham_(Violation)"
REVOCATION_SHEET_NAME = "04_Thu_hoi_(Revocation)"
DATA_STANDARDIZATION_SHEET_NAME = "05_Chuan_hoa_du_lieu"
STATUS_HISTORY_SHEET_NAME = "06_Lich_su_trang_thai"
NAVIGATION_ROW = 1
ENTERPRISE_GROUP_HEADER_ROW = 2
ENTERPRISE_HEADER_ROW = 3
ENTERPRISE_DATA_START_ROW = 4
DETAIL_HEADER_ROW = 2
DETAIL_DATA_START_ROW = 3
NAVIGATION_ROW_HEIGHT = 24.0
OVERVIEW_GROUP_HEADER_HEIGHT = 18.0
OVERVIEW_HEADER_MIN_HEIGHT = 24.0
OVERVIEW_HEADER_EXTRA_LINE_HEIGHT = 7.0
OVERVIEW_BODY_BASE_HEIGHT = 18.0
OVERVIEW_BODY_EXTRA_LINE_HEIGHT = 5.4
DETAIL_HEADER_MIN_HEIGHT = 24.0
DETAIL_HEADER_EXTRA_LINE_HEIGHT = 7.0
DETAIL_BODY_BASE_HEIGHT = 18.5
DETAIL_BODY_EXTRA_LINE_HEIGHT = 6.5
ATTENTION_ROW_FILL = PatternFill(fill_type="solid", fgColor="FDECEC")
NAVIGATION_FILL = PatternFill(fill_type="solid", fgColor="EAF3FF")
NAVIGATION_ACTIVE_FILL = PatternFill(fill_type="solid", fgColor="D9EAD3")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply worksheet autofilters without changing user-facing layout."
    )
    parser.add_argument(
        "--xlsx-path",
        required=True,
        help="Path to the exported .xlsx workbook.",
    )
    return parser.parse_args()


def export_excel_settings() -> dict[str, object]:
    return dict(load_export_user_config().get("excel", {}))


def export_uniform_font_size() -> float:
    configured = export_excel_settings().get("uniform_font_size", 9)
    try:
        size = float(configured)
    except (TypeError, ValueError):
        size = 9.0
    return max(size, 6.0)


def export_uniform_font_family() -> str:
    configured = str(export_excel_settings().get("uniform_font_family", "Calibri") or "").strip()
    return configured or "Calibri"


def worksheet_filter_ref(max_row: int, max_column: int, header_row: int) -> str:
    end_col = get_column_letter(max_column)
    return f"A{header_row}:{end_col}{max_row}"


def is_enterprise_overview_sheet(worksheet) -> bool:
    return worksheet.title == ENTERPRISE_SHEET_NAME


def worksheet_freeze_ref(worksheet) -> str:
    if is_enterprise_overview_sheet(worksheet):
        if not bool(export_excel_settings().get("freeze_overview_until_short_name", True)):
            return f"C{ENTERPRISE_DATA_START_ROW}"
        short_name_column = find_header_column(
            worksheet,
            lambda key: "tendoanhnghiepviettat" in key,
            header_row=ENTERPRISE_HEADER_ROW,
        )
        frozen_columns = min(short_name_column or 2, worksheet.max_column)
        return f"{get_column_letter(frozen_columns + 1)}{ENTERPRISE_DATA_START_ROW}"
    frozen_columns = min(2, worksheet.max_column)
    return f"{get_column_letter(frozen_columns + 1)}{DETAIL_DATA_START_ROW}"


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def norm_key(value: str) -> str:
    lowered = normalize_text(value).lower().replace("đ", "d")
    ascii_folded = unicodedata.normalize("NFKD", lowered).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", ascii_folded)


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def visible_line_length(value: str) -> int:
    return max((len(line.strip()) for line in str(value or "").splitlines() or [""]), default=0)


def percentile(values: list[int], ratio: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    index = int(round((len(ordered) - 1) * ratio))
    return ordered[max(0, min(index, len(ordered) - 1))]


def header_display_text(value: str) -> str:
    text = normalize_text(value)
    if not text:
        return ""
    if "(" in text:
        text = text.split("(", 1)[0].strip()
    return text


def find_header_column(worksheet, matcher, *, header_row: int = 1) -> int | None:
    for column_index in range(1, worksheet.max_column + 1):
        header_value = normalize_text(str(worksheet.cell(header_row, column_index).value or ""))
        if matcher(norm_key(header_value)):
            return column_index
    return None


def build_company_row_map(worksheet, *, header_row: int = 1) -> dict[str, int]:
    company_code_column = find_header_column(
        worksheet,
        lambda key: "masodoanhnghiep" in key,
        header_row=header_row,
    )
    if company_code_column is None:
        return {}
    company_row_map: dict[str, int] = {}
    for row_index in range(header_row + 1, worksheet.max_row + 1):
        company_code = normalize_text(
            str(worksheet.cell(row_index, company_code_column).value or "")
        )
        if company_code and company_code not in company_row_map:
            company_row_map[company_code] = row_index
    return company_row_map


def workbook_navigation_items(workbook) -> list[tuple[str, str]]:
    items = [
        (SEARCH_SHEET_NAME, "00 Search"),
        (ENTERPRISE_SHEET_NAME, "01 Ho so"),
        (WARNING_SHEET_NAME, "02 CB"),
        (VIOLATION_SHEET_NAME, "03 VP"),
        (REVOCATION_SHEET_NAME, "04 TH"),
        (DATA_STANDARDIZATION_SHEET_NAME, "05 CH"),
        (STATUS_HISTORY_SHEET_NAME, "06 LS"),
    ]
    return [(sheet_name, label) for sheet_name, label in items if sheet_name in workbook.sheetnames]


def has_fixed_navigation_row(worksheet) -> bool:
    return normalize_text(str(worksheet.cell(NAVIGATION_ROW, 1).value or "")).lower() == "menu"


def ensure_fixed_navigation_rows(workbook) -> None:
    for worksheet in workbook.worksheets:
        if has_fixed_navigation_row(worksheet):
            continue
        worksheet.insert_rows(NAVIGATION_ROW, amount=1)


def apply_fixed_navigation_menu(workbook) -> None:
    for worksheet in workbook.worksheets:
        nav_row = NAVIGATION_ROW
        worksheet.row_dimensions[nav_row].height = NAVIGATION_ROW_HEIGHT

        menu_cell = worksheet.cell(nav_row, 1)
        menu_cell.value = "MENU"
        menu_cell.fill = copy(NAVIGATION_FILL)
        menu_font = copy(menu_cell.font)
        menu_font.bold = True
        menu_cell.font = menu_font
        menu_alignment = copy(menu_cell.alignment)
        menu_alignment.horizontal = "center"
        menu_alignment.vertical = "center"
        menu_cell.alignment = menu_alignment

        navigation_items = workbook_navigation_items(workbook)
        for offset, (target_sheet, label) in enumerate(navigation_items, start=2):
            nav_cell = worksheet.cell(nav_row, offset)
            nav_cell.value = label
            nav_alignment = copy(nav_cell.alignment)
            nav_alignment.horizontal = "center"
            nav_alignment.vertical = "center"
            nav_alignment.wrap_text = True
            nav_cell.alignment = nav_alignment
            nav_cell.fill = copy(NAVIGATION_FILL)
            nav_font = copy(nav_cell.font)
            nav_font.bold = True
            nav_cell.font = nav_font
            if worksheet.title == target_sheet:
                nav_cell.fill = copy(NAVIGATION_ACTIVE_FILL)
                active_font = copy(nav_cell.font)
                active_font.color = "1F4E78"
                nav_cell.font = active_font
                nav_cell.hyperlink = None
            elif target_sheet in workbook.sheetnames:
                apply_internal_hyperlink(
                    nav_cell,
                    target_sheet=target_sheet,
                    target_row=NAVIGATION_ROW,
                    force_bold=True,
                )


def apply_internal_hyperlink(
    cell,
    *,
    target_sheet: str,
    target_row: int,
    display_text: str | None = None,
    force_bold: bool = False,
) -> None:
    if display_text is not None and not normalize_text(str(cell.value or "")):
        cell.value = display_text
    current_font = copy(cell.font)
    current_font.underline = "single"
    current_font.color = "0563C1"
    if force_bold:
        current_font.bold = True
    cell.font = current_font
    cell.hyperlink = f"#'{target_sheet}'!A{max(int(target_row or 1), 1)}"


def apply_uniform_font_sizes(workbook) -> None:
    target_size = export_uniform_font_size()
    target_family = export_uniform_font_family()
    for worksheet in workbook.worksheets:
        for row in worksheet.iter_rows():
            for cell in row:
                current_font = copy(cell.font)
                current_font.sz = target_size
                current_font.name = target_family
                cell.font = current_font


def apply_enterprise_navigation_links(workbook) -> None:
    if ENTERPRISE_SHEET_NAME not in workbook.sheetnames:
        return

    enterprise_sheet = workbook[ENTERPRISE_SHEET_NAME]
    company_code_column = find_header_column(
        enterprise_sheet,
        lambda key: "masodoanhnghiep" in key,
        header_row=ENTERPRISE_HEADER_ROW,
    )
    if company_code_column is None:
        return

    link_specs = [
        {
            "column_match": lambda key: key == "warning" or "theodoichitietcb" in key,
            "target_sheet": WARNING_SHEET_NAME,
            "force_bold": True,
            "default_target_row": DETAIL_DATA_START_ROW,
        },
        {
            "column_match": lambda key: key == "violation" or "theodoichitietvp" in key,
            "target_sheet": VIOLATION_SHEET_NAME,
            "force_bold": True,
            "default_target_row": DETAIL_DATA_START_ROW,
        },
        {
            "column_match": lambda key: key == "revocation" or "theodoichitietrevo" in key,
            "target_sheet": REVOCATION_SHEET_NAME,
            "force_bold": True,
            "default_target_row": DETAIL_DATA_START_ROW,
        },
        {
            "column_match": lambda key: "lichsutrangthai" in key or "statushistory" in key,
            "target_sheet": STATUS_HISTORY_SHEET_NAME,
            "default_target_row": DETAIL_DATA_START_ROW,
            "blank_label": "Mở",
        },
    ]
    target_row_maps = {
        sheet_name: (
            build_company_row_map(workbook[sheet_name], header_row=DETAIL_HEADER_ROW)
            if sheet_name in workbook.sheetnames
            else {}
        )
        for sheet_name in [
            WARNING_SHEET_NAME,
            VIOLATION_SHEET_NAME,
            REVOCATION_SHEET_NAME,
            STATUS_HISTORY_SHEET_NAME,
        ]
    }

    for spec in link_specs:
        link_column = find_header_column(
            enterprise_sheet,
            spec["column_match"],
            header_row=ENTERPRISE_HEADER_ROW,
        )
        if link_column is None or spec["target_sheet"] not in workbook.sheetnames:
            continue
        target_row_map = target_row_maps.get(spec["target_sheet"], {})
        for row_index in range(ENTERPRISE_DATA_START_ROW, enterprise_sheet.max_row + 1):
            cell = enterprise_sheet.cell(row_index, link_column)
            cell_value = normalize_text(str(cell.value or ""))
            if not cell_value and not spec.get("blank_label"):
                continue
            company_code = normalize_text(
                str(enterprise_sheet.cell(row_index, company_code_column).value or "")
            )
            if not company_code:
                continue
            target_row = target_row_map.get(company_code, spec.get("default_target_row", 1))
            apply_internal_hyperlink(
                cell,
                target_sheet=spec["target_sheet"],
                target_row=target_row,
                display_text=spec.get("blank_label"),
                force_bold=bool(spec.get("force_bold", False)),
            )


def apply_detail_sheet_return_links(workbook) -> None:
    if ENTERPRISE_SHEET_NAME not in workbook.sheetnames:
        return

    overview_sheet = workbook[ENTERPRISE_SHEET_NAME]
    overview_row_map = build_company_row_map(overview_sheet, header_row=ENTERPRISE_HEADER_ROW)
    if not overview_row_map:
        return

    for worksheet in workbook.worksheets:
        if worksheet.title == ENTERPRISE_SHEET_NAME or worksheet.max_row < 2:
            continue

        company_code_column = find_header_column(
            worksheet,
            lambda key: "masodoanhnghiep" in key,
            header_row=DETAIL_HEADER_ROW,
        )
        if company_code_column is None:
            continue

        enterprise_name_column = find_header_column(
            worksheet,
            lambda key: "tendoanhnghiep" in key and "viettat" not in key,
            header_row=DETAIL_HEADER_ROW,
        )

        for row_index in range(DETAIL_DATA_START_ROW, worksheet.max_row + 1):
            company_code = normalize_text(
                str(worksheet.cell(row_index, company_code_column).value or "")
            )
            if not company_code:
                continue
            target_row = overview_row_map.get(company_code, ENTERPRISE_DATA_START_ROW)

            code_cell = worksheet.cell(row_index, company_code_column)
            if normalize_text(str(code_cell.value or "")):
                apply_internal_hyperlink(
                    code_cell,
                    target_sheet=ENTERPRISE_SHEET_NAME,
                    target_row=target_row,
                )

            if enterprise_name_column is not None:
                name_cell = worksheet.cell(row_index, enterprise_name_column)
                if normalize_text(str(name_cell.value or "")):
                    apply_internal_hyperlink(
                        name_cell,
                        target_sheet=ENTERPRISE_SHEET_NAME,
                        target_row=target_row,
                    )


def apply_search_index_source_links(workbook) -> None:
    if SEARCH_SHEET_NAME not in workbook.sheetnames:
        return

    worksheet = workbook[SEARCH_SHEET_NAME]
    source_sheet_column = find_header_column(
        worksheet,
        lambda key: "sheetnguon" in key or "sourcesheet" in key,
        header_row=DETAIL_HEADER_ROW,
    )
    source_row_column = find_header_column(
        worksheet,
        lambda key: "dongnguon" in key or "sourcerow" in key,
        header_row=DETAIL_HEADER_ROW,
    )
    open_column = find_header_column(
        worksheet,
        lambda key: "modongnguon" in key or "opensource" in key,
        header_row=DETAIL_HEADER_ROW,
    )
    if source_sheet_column is None or source_row_column is None or open_column is None:
        return

    for row_index in range(DETAIL_DATA_START_ROW, worksheet.max_row + 1):
        target_sheet = normalize_text(str(worksheet.cell(row_index, source_sheet_column).value or ""))
        if not target_sheet or target_sheet not in workbook.sheetnames:
            continue
        try:
            target_row = int(str(worksheet.cell(row_index, source_row_column).value or "1"))
        except ValueError:
            target_row = 1
        apply_internal_hyperlink(
            worksheet.cell(row_index, open_column),
            target_sheet=target_sheet,
            target_row=target_row + 1,
            display_text="Open",
            force_bold=True,
        )


def review_summary_needs_attention(value: str) -> bool:
    text = normalize_text(value)
    if not text:
        return False
    count_matches = re.findall(r":\s*(\d+)", text)
    if count_matches:
        return any(int(item) > 0 for item in count_matches)
    key = norm_key(text)
    return "canxemlai" in key or "needreview" in key


def row_has_nonempty_payload(worksheet, row_index: int, *, start_column: int) -> bool:
    for column_index in range(start_column, worksheet.max_column + 1):
        value = normalize_text(str(worksheet.cell(row_index, column_index).value or ""))
        if value:
            return True
    return False


def highlight_row(worksheet, row_index: int) -> None:
    for column_index in range(1, worksheet.max_column + 1):
        worksheet.cell(row_index, column_index).fill = copy(ATTENTION_ROW_FILL)


def apply_attention_row_highlights(worksheet, *, header_row: int) -> None:
    if not bool(export_excel_settings().get("highlight_attention_rows", True)):
        return
    if worksheet.max_row <= header_row:
        return

    if is_enterprise_overview_sheet(worksheet):
        summary_column = find_header_column(
            worksheet,
            lambda key: "tongquan" in key or "needreview" in key,
            header_row=header_row,
        )
        warning_column = find_header_column(
            worksheet,
            lambda key: key == "warning" or "theodoichitietcb" in key,
            header_row=header_row,
        )
        violation_column = find_header_column(
            worksheet,
            lambda key: key == "violation" or "theodoichitietvp" in key,
            header_row=header_row,
        )
        revocation_column = find_header_column(
            worksheet,
            lambda key: key == "revocation" or "theodoichitietrevo" in key,
            header_row=header_row,
        )
        review_columns = [
            column for column in [warning_column, violation_column, revocation_column] if column
        ]
        for row_index in range(ENTERPRISE_DATA_START_ROW, worksheet.max_row + 1):
            summary_value = (
                str(worksheet.cell(row_index, summary_column).value or "") if summary_column else ""
            )
            has_review_code = any(
                normalize_text(str(worksheet.cell(row_index, column).value or ""))
                for column in review_columns
            )
            if review_summary_needs_attention(summary_value) or has_review_code:
                highlight_row(worksheet, row_index)
        return

    if worksheet.title == WARNING_SHEET_NAME:
        code_column = find_header_column(
            worksheet,
            lambda key: "macanhbao" in key or key == "warning",
            header_row=header_row,
        )
    elif worksheet.title == VIOLATION_SHEET_NAME:
        code_column = find_header_column(
            worksheet,
            lambda key: "mavipham" in key or key == "violation",
            header_row=header_row,
        )
    elif worksheet.title == REVOCATION_SHEET_NAME:
        code_column = find_header_column(
            worksheet,
            lambda key: "mathuhoi" in key or key == "revocation",
            header_row=header_row,
        )
    else:
        return

    for row_index in range(header_row + 1, worksheet.max_row + 1):
        if code_column:
            code_value = normalize_text(str(worksheet.cell(row_index, code_column).value or ""))
            if code_value:
                highlight_row(worksheet, row_index)
                continue
        if worksheet.title == REVOCATION_SHEET_NAME and row_has_nonempty_payload(
            worksheet, row_index, start_column=5
        ):
            highlight_row(worksheet, row_index)


def merge_enterprise_group_headers(worksheet) -> None:
    if not is_enterprise_overview_sheet(worksheet) or worksheet.max_column < 5:
        return
    existing_ranges = {str(cell_range) for cell_range in worksheet.merged_cells.ranges}
    group_range = f"C{ENTERPRISE_GROUP_HEADER_ROW}:E{ENTERPRISE_GROUP_HEADER_ROW}"
    if group_range not in existing_ranges:
        worksheet.merge_cells(
            start_row=ENTERPRISE_GROUP_HEADER_ROW,
            start_column=3,
            end_row=ENTERPRISE_GROUP_HEADER_ROW,
            end_column=5,
        )
    if worksheet.max_column >= 6:
        profile_range = (
            f"F{ENTERPRISE_GROUP_HEADER_ROW}:"
            f"{get_column_letter(worksheet.max_column)}{ENTERPRISE_GROUP_HEADER_ROW}"
        )
        if profile_range not in existing_ranges:
            worksheet.merge_cells(
                start_row=ENTERPRISE_GROUP_HEADER_ROW,
                start_column=6,
                end_row=ENTERPRISE_GROUP_HEADER_ROW,
                end_column=worksheet.max_column,
            )


def collect_column_lengths(
    worksheet, *, column_index: int, header_row: int
) -> dict[str, int | str]:
    header_value = normalize_text(str(worksheet.cell(header_row, column_index).value or ""))
    header_length = visible_line_length(header_display_text(header_value))
    lengths: list[int] = []
    for row_index in range(header_row + 1, worksheet.max_row + 1):
        cell_value = worksheet.cell(row_index, column_index).value
        if cell_value is None:
            continue
        length = visible_line_length(str(cell_value))
        if length:
            lengths.append(length)
    return {
        "header_value": header_value,
        "header_length": header_length,
        "sample_count": len(lengths),
        "p75": percentile(lengths, 0.75),
        "p85": percentile(lengths, 0.85),
        "max_length": max(lengths, default=0),
    }


def recommended_column_width(
    worksheet, *, header_value: str, header_length: int, p75: int, p85: int, max_length: int
) -> float:
    key = norm_key(header_value)
    sample_length = max(p85, min(max_length, p75 + 4), header_length)

    if key in {"sttno", "stt"}:
        return clamp(3.0 + (sample_length * 0.78), 4.4, 5.5)
    if "tongquan" in key or "needreview" in key:
        return clamp(13.0 + (sample_length * 0.16), 18.0, 26.0)
    if key in {"warning", "violation", "revocation"} or "theodoichitiet" in key:
        return clamp(3.4 + (sample_length * 0.62), 7.8, 10.2)
    if "tendoanhnghiepviettat" in key or "shortname" in key:
        return clamp(7.0 + (sample_length * 0.35), 11.0, 18.0)
    if (
        "lydoyeucaubaocaocuthe" in key
        or "reasonrequiredreportdetail" in key
        or "diachithuongtru" in key
        or "permanentaddress" in key
        or "thongdiepmessage" in key
    ):
        return clamp(8.0 + (sample_length * 0.34), 18.0, 36.0)
    if "tendoanhnghiep" in key or "enterprisename" in key:
        return clamp(8.0 + (sample_length * 0.45), 18.0, 28.0)
    if "trangthai" in key or "statushistory" in key:
        return clamp(6.0 + (sample_length * 0.28), 10.5, 18.0)
    if "loaihinhdoanhnghiep" in key or "enterprisetype" in key:
        return clamp(7.5 + (sample_length * 0.24), 13.0, 18.0)
    if (
        "thongtinnguoidaidienphapluat" in key
        or "legalrepresentativeinformation" in key
        or "nguoitao" in key
        or "createdby" in key
    ):
        return clamp(6.0 + (sample_length * 0.36), 11.0, 16.0)
    if (
        "masodoanhnghiep" in key
        or "masonoibo" in key
        or "idnumber" in key
        or "ngaythangnamsinh" in key
        or "dateofbirth" in key
        or "lancapnhatgannhat" in key
        or "lastupdatedat" in key
        or key.endswith("code")
    ):
        return clamp(4.5 + (sample_length * 0.62), 9.5, 13.0)
    if (
        "gioitinh" in key
        or "gender" in key
        or "khoadoanhnghiep" in key
        or "enterpriselock" in key
        or "trangthaikhoa" in key
    ):
        return clamp(4.5 + (sample_length * 0.65), 8.0, 10.5)
    if (
        "tinhthanhpho" in key
        or "provincecity" in key
        or "quanhuyen" in key
        or "district" in key
        or "phuongxa" in key
        or "wardcommune" in key
    ):
        return clamp(5.0 + (sample_length * 0.42), 10.0, 14.0)
    if "tieude" in key or "title" in key:
        return clamp(6.0 + (sample_length * 0.34), 13.0, 20.0)
    return clamp(6.0 + (sample_length * 0.4), 10.0, 18.0)


def apply_dynamic_column_widths(worksheet, *, header_row: int) -> None:
    if not bool(export_excel_settings().get("auto_fit_columns", True)):
        return
    for column_index in range(1, worksheet.max_column + 1):
        stats = collect_column_lengths(worksheet, column_index=column_index, header_row=header_row)
        width = recommended_column_width(
            worksheet,
            header_value=str(stats["header_value"]),
            header_length=int(stats["header_length"]),
            p75=int(stats["p75"]),
            p85=int(stats["p85"]),
            max_length=int(stats["max_length"]),
        )
        worksheet.column_dimensions[get_column_letter(column_index)].width = round(width, 2)


def build_merged_width_map(worksheet) -> dict[tuple[int, int], float]:
    merged_width_map: dict[tuple[int, int], float] = {}
    for merged_range in worksheet.merged_cells.ranges:
        min_col, min_row, max_col, max_row = merged_range.bounds
        if min_row != max_row:
            continue
        total_width = 0.0
        for column_index in range(min_col, max_col + 1):
            letter = get_column_letter(column_index)
            total_width += float(worksheet.column_dimensions[letter].width or 8.43)
        merged_width_map[(min_row, min_col)] = total_width
    return merged_width_map


def wrap_line_count(text: str, width_chars: int) -> int:
    if not text:
        return 1
    safe_width = max(width_chars, 1)
    total_lines = 0
    for raw_line in str(text).splitlines() or [""]:
        line = raw_line or ""
        wrapped_lines = textwrap.wrap(
            line,
            width=safe_width,
            break_long_words=True,
            break_on_hyphens=False,
            replace_whitespace=False,
            drop_whitespace=False,
        )
        total_lines += max(len(wrapped_lines), 1)
    return max(total_lines, 1)


def estimate_row_layout(
    worksheet, row_index: int, merged_width_map: dict[tuple[int, int], float]
) -> tuple[int, float]:
    max_lines = 0
    max_font_size = 0.0
    for column_index in range(1, worksheet.max_column + 1):
        cell = worksheet.cell(row_index, column_index)
        value = "" if cell.value is None else str(cell.value)
        if not value:
            continue
        if (
            cell.coordinate in worksheet.merged_cells
            and (row_index, column_index) not in merged_width_map
        ):
            continue
        base_width = merged_width_map.get((row_index, column_index))
        if base_width is None:
            letter = get_column_letter(column_index)
            base_width = float(worksheet.column_dimensions[letter].width or 8.43)
        cell_font_size = float(cell.font.sz or 11)
        width_factor = 0.98 if is_enterprise_overview_sheet(worksheet) else 0.95
        font_ratio = 11.0 / max(cell_font_size, 7.0)
        width_chars = max(int(base_width * width_factor * font_ratio), 8)
        line_count = (
            wrap_line_count(value, width_chars)
            if cell.alignment.wrap_text
            else max(len(str(value).splitlines()), 1)
        )
        max_lines = max(max_lines, line_count)
        max_font_size = max(max_font_size, cell_font_size)
    return max_lines, max_font_size or 11.0


def row_height_for_layout(
    worksheet, *, row_index: int, header_row: int, line_count: int, font_size: float
) -> float:
    safe_line_count = max(line_count, 1)
    if row_index == NAVIGATION_ROW:
        return NAVIGATION_ROW_HEIGHT
    if is_enterprise_overview_sheet(worksheet):
        if row_index == ENTERPRISE_GROUP_HEADER_ROW:
            return OVERVIEW_GROUP_HEADER_HEIGHT
        if row_index <= header_row:
            estimated = OVERVIEW_HEADER_MIN_HEIGHT + (
                max(safe_line_count - 1, 0) * OVERVIEW_HEADER_EXTRA_LINE_HEIGHT
            )
            if font_size >= 10:
                estimated += 1
            return round(max(OVERVIEW_HEADER_MIN_HEIGHT, estimated), 1)
        estimated = OVERVIEW_BODY_BASE_HEIGHT + (
            max(safe_line_count - 1, 0) * OVERVIEW_BODY_EXTRA_LINE_HEIGHT
        )
        return max(
            OVERVIEW_BODY_BASE_HEIGHT,
            round(estimated, 1),
        )
    if row_index <= header_row:
        estimated = DETAIL_HEADER_MIN_HEIGHT + (
            max(safe_line_count - 1, 0) * DETAIL_HEADER_EXTRA_LINE_HEIGHT
        )
        if font_size >= 10:
            estimated += 1
        return max(
            DETAIL_HEADER_MIN_HEIGHT,
            round(estimated, 1),
        )
    estimated = DETAIL_BODY_BASE_HEIGHT + (
        max(safe_line_count - 1, 0) * DETAIL_BODY_EXTRA_LINE_HEIGHT
    )
    return max(
        DETAIL_BODY_BASE_HEIGHT,
        round(estimated, 1),
    )


def apply_row_heights(worksheet, *, header_row: int) -> None:
    if not bool(export_excel_settings().get("auto_fit_rows", True)):
        return
    merged_width_map = build_merged_width_map(worksheet)
    for row_index in range(1, worksheet.max_row + 1):
        line_count, font_size = estimate_row_layout(worksheet, row_index, merged_width_map)
        if line_count <= 0:
            continue
        worksheet.row_dimensions[row_index].height = row_height_for_layout(
            worksheet,
            row_index=row_index,
            header_row=header_row,
            line_count=line_count,
            font_size=font_size,
        )


def main() -> int:
    args = parse_args()
    xlsx_path = Path(args.xlsx_path).resolve()
    if not xlsx_path.exists():
        raise FileNotFoundError(f"Missing workbook: {xlsx_path}")

    workbook = load_workbook(xlsx_path)
    ensure_fixed_navigation_rows(workbook)
    apply_fixed_navigation_menu(workbook)
    apply_uniform_font_sizes(workbook)
    sheet_results: list[dict[str, str | int]] = []

    for worksheet in workbook.worksheets:
        if worksheet.max_row < 1 or worksheet.max_column < 1:
            continue
        if is_enterprise_overview_sheet(worksheet):
            merge_enterprise_group_headers(worksheet)
            header_row = ENTERPRISE_HEADER_ROW
        else:
            header_row = DETAIL_HEADER_ROW
        apply_dynamic_column_widths(worksheet, header_row=header_row)
        filter_ref = worksheet_filter_ref(worksheet.max_row, worksheet.max_column, header_row)
        freeze_ref = worksheet_freeze_ref(worksheet)
        worksheet.auto_filter.ref = filter_ref
        worksheet.freeze_panes = freeze_ref
        apply_row_heights(worksheet, header_row=header_row)
        apply_attention_row_highlights(worksheet, header_row=header_row)
        sheet_results.append(
            {
                "sheet_name": worksheet.title,
                "filter_ref": filter_ref,
                "freeze_ref": freeze_ref,
                "header_row": header_row,
                "max_row": worksheet.max_row,
                "max_column": worksheet.max_column,
            }
        )

    apply_enterprise_navigation_links(workbook)
    apply_detail_sheet_return_links(workbook)
    apply_search_index_source_links(workbook)
    workbook.save(xlsx_path)
    print(
        json.dumps(
            {
                "xlsx_path": str(xlsx_path),
                "sheet_count": len(sheet_results),
                "sheets": sheet_results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
