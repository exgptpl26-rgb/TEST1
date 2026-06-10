from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path
from typing import Any

from config.export_settings import load_export_user_config


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract clean enterprise-only export data from SQLite."
    )
    parser.add_argument(
        "--db-path",
        default="data/business_violation.sqlite",
        help="Path to SQLite database.",
    )
    parser.add_argument(
        "--run-ref",
        default="",
        help="Portal run_ref to export. Default = latest lookup_profile run in SQLite.",
    )
    parser.add_argument(
        "--export-mode",
        choices=["new", "append"],
        default="new",
        help=(
            "Export mode. "
            "'new' = export one run_ref. "
            "'append' = rebuild cumulative latest state per company from SQLite."
        ),
    )
    return parser.parse_args()


CANONICAL_REPRESENTATIVE_LABEL = "Thông tin Người đại diện pháp luật"
ENTERPRISE_EXPORT_LABEL_ALIASES = {
    "thongtinnguoiaidienphapluat": CANONICAL_REPRESENTATIVE_LABEL,
    "thongtinnguoidaidienphapluat": CANONICAL_REPRESENTATIVE_LABEL,
    "nguoidaidienphapluat": CANONICAL_REPRESENTATIVE_LABEL,
    "nguoidaidientheophapluat": CANONICAL_REPRESENTATIVE_LABEL,
}
ENTERPRISE_EXPORT_NOISE_HINTS = (
    "doichieuvoithongtintu",
    "csdlqg",
    "theocongvan",
    "trongdoconoidung",
)
REVIEW_COLUMN_LABEL = "CỘT THEO DÕI (NEED REVIEW)"
MESSAGE_COLUMN_LABEL = "message"
ROW_NUMBER_COLUMN_LABEL = "STT"
WARNING_DETAIL_COLUMN_LABEL = "Theo dõi chi tiết - CB"
VIOLATION_DETAIL_COLUMN_LABEL = "Theo dõi chi tiết - VP"
REVOCATION_DETAIL_COLUMN_LABEL = "Theo dõi chi tiết - REVO"
WARNING_SHEET_NAME = "02_Canh_bao_(Warning)"
VIOLATION_SHEET_NAME = "03_Vi_pham_(Violation)"
REVOCATION_SHEET_NAME = "04_Thu_hoi_(Revocation)"
DATA_STANDARDIZATION_SHEET_NAME = "05_Chuan_hoa_du_lieu"
STATUS_HISTORY_SHEET_NAME = "06_Lich_su_trang_thai"
GENERIC_LAYOUT_COLUMN_RE = re.compile(r"^col_\d+$", re.IGNORECASE)
STATUS_HISTORY_HEADERS = [
    "STT",
    "Ngày giờ thay đổi trạng thái",
    "Trạng thái",
    "Người thay đổi tình trạng",
    "Ghi chú",
]
STATUS_HISTORY_ROW_RE = re.compile(r"\d{2}/\d{2}/\d{4}( \d{2}:\d{2}:\d{2})?")
NO_DATA_HINTS = (
    "chua co",
    "khong co",
    "không có",
    "chưa có",
)
USER_FACING_LABELS = {
    "stt": "STT (No.)",
    "masodoanhnghiep": "Mã số doanh nghiệp (Enterprise registration code)",
    "tendoanhnghiep": "Tên doanh nghiệp (Enterprise name)",
    "tendoanhnghiepviettat": "Tên doanh nghiệp viết tắt (Short name)",
    "masonoibo": "Mã số nội bộ (Internal portal code)",
    "trangthaidoanhnghiep": "Trạng thái doanh nghiệp (Enterprise status)",
    "trangthaihaukiem": "Trạng thái hậu kiểm (Post-inspection status)",
    "trangthaikhoa": "Trạng thái khóa (Lock status)",
    "cottheodoineedreview": "CỘT THEO DÕI (Need review summary)",
    "tendoanhnghiepvietbangtiengviet": "Tên doanh nghiệp viết bằng tiếng Việt (Vietnamese enterprise name)",
    "loaihinhdoanhnghiep": "Loại hình doanh nghiệp (Enterprise type)",
    "lichsutrangthai": "Lịch sử trạng thái (Status history)",
    "thongtinnguoidaidienphapluat": "Thông tin Người đại diện pháp luật (Legal representative information)",
    "thongtinnguoiaidienphapluat": "Thông tin Người đại diện pháp luật (Legal representative information)",
    "socccdddcn": "Số CCCD/ĐDCN (ID number)",
    "socccddcn": "Số CCCD/ĐDCN (ID number)",
    "ngaythangnamsinh": "Ngày/tháng/năm sinh (Date of birth)",
    "gioitinh": "Giới tính (Gender)",
    "diachithuongtru": "Địa chỉ thường trú (Permanent address)",
    "iachithuongtru": "Địa chỉ thường trú (Permanent address)",
    "tinhthanhpho": "Tỉnh, thành phố (Province/City)",
    "quanhuyen": "Quận, huyện (District)",
    "phuongxa": "Phường, xã (Ward/Commune)",
    "lancapnhatgannhat": "Lần cập nhật gần nhất (Last updated at)",
    "macanhbao": "Mã cảnh báo (Warning code)",
    "tieude": "Tiêu đề (Title)",
    "tieue": "Tiêu đề (Title)",
    "ngaybatdauthoihan": "Ngày bắt đầu thời hạn (Start date)",
    "ngaybatauthoihan": "Ngày bắt đầu thời hạn (Start date)",
    "ngayketthucthoihan": "Ngày kết thúc thời hạn (End date)",
    "lydoyeucaubaocaocuthe": "Lý do/Yêu cầu báo cáo cụ thể (Reason/Required report detail)",
    "khoadoanhnghiep": "Khóa doanh nghiệp (Enterprise lock)",
    "nguoitao": "Người tạo (Created by)",
    "tinhtranghoso": "Tình trạng hồ sơ (Record status)",
    "mavipham": "Mã vi phạm (Violation code)",
    "ngaygiothaydoitrangthai": "Ngày giờ thay đổi trạng thái (Status changed at)",
    "trangthai": "Trạng thái (Status)",
    "nguoithaydoitinhtrang": "Người thay đổi tình trạng (Changed by)",
    "ghichu": "Ghi chú (Note)",
    "hosonguon": "Hồ sơ nguồn (Source record)",
    "message": "Thông điệp (Message)",
    "theodoichitietcb": "Theo dõi chi tiết - CB (Warning)",
    "theodoichitietvp": "Theo dõi chi tiết - VP (Violation)",
    "theodoichitietrevo": "Theo dõi chi tiết - REVO (Revocation)",
}


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def norm_key(value: str) -> str:
    lowered = normalize_text(value).lower()
    lowered = lowered.replace("đ", "d")
    ascii_folded = unicodedata.normalize("NFKD", lowered).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", ascii_folded)


def to_user_facing_label(label: str) -> str:
    clean_label = normalize_text(label)
    if not clean_label:
        return clean_label
    return USER_FACING_LABELS.get(norm_key(clean_label), clean_label)


def to_user_facing_message(value: str) -> str:
    clean_value = normalize_text(value)
    if not clean_value:
        return clean_value
    normalized_value = norm_key(clean_value)
    if "chuaco" in normalized_value or "khongco" in normalized_value:
        if "canhbao" in normalized_value:
            return f"{clean_value} (No warning records for this enterprise)"
        if "vipham" in normalized_value:
            return f"{clean_value} (No violation notice records for this enterprise)"
        if "thuhoi" in normalized_value:
            return f"{clean_value} (No revocation records for this enterprise)"
        if "chuanhoa" in normalized_value or "dulieu" in normalized_value:
            return f"{clean_value} (No data standardization records for this enterprise)"
        return f"{clean_value} (No records for this enterprise)"
    return clean_value


def normalize_multiline_value(value: Any) -> str:
    lines = [normalize_text(str(line)) for line in str(value or "").splitlines()]
    return "\n".join(line for line in lines if line)


def localize_user_facing_value(column_name: str, value: Any) -> str:
    normalized_column = norm_key(column_name)
    if normalized_column in {
        norm_key(WARNING_DETAIL_COLUMN_LABEL),
        norm_key(VIOLATION_DETAIL_COLUMN_LABEL),
        norm_key(REVOCATION_DETAIL_COLUMN_LABEL),
    }:
        return normalize_multiline_value(value)
    clean_value = normalize_text(str(value or ""))
    if not clean_value:
        return ""
    if normalized_column == norm_key(MESSAGE_COLUMN_LABEL):
        return to_user_facing_message(clean_value)
    return clean_value


def localize_sheet_for_user(sheet: dict[str, Any]) -> dict[str, Any]:
    original_columns = list(sheet.get("columns", []))
    localized_columns = [to_user_facing_label(column) for column in original_columns]
    localized_rows: list[dict[str, str]] = []
    for row in sheet.get("rows", []):
        localized_row: dict[str, str] = {}
        for column in original_columns:
            localized_row[to_user_facing_label(column)] = localize_user_facing_value(
                column, row.get(column, "")
            )
        localized_rows.append(localized_row)
    return {
        "sheet_name": sheet.get("sheet_name", ""),
        "columns": localized_columns,
        "rows": localized_rows,
    }


def looks_like_punctuation_label(label: str) -> bool:
    clean_label = normalize_text(label)
    if not clean_label:
        return True
    return not any(character.isalnum() for character in clean_label)


def is_enterprise_noise_label(label: str) -> bool:
    clean_label = normalize_text(label)
    normalized_label = norm_key(clean_label)
    if not normalized_label:
        return True
    if normalized_label.startswith("theocongvan"):
        return True
    return any(hint in normalized_label for hint in ENTERPRISE_EXPORT_NOISE_HINTS)


def strip_enterprise_audit_suffixes(value: str) -> str:
    parts = [
        normalize_text(part) for part in normalize_text(value).split("|") if normalize_text(part)
    ]
    while parts:
        tail_key = norm_key(parts[-1])
        if "doichieuvoithongtintu" in tail_key or "csdlqg" in tail_key:
            parts.pop()
            continue
        break
    return " | ".join(parts)


def sanitize_enterprise_fact(label: str, value: str) -> tuple[str, str] | None:
    clean_label = normalize_text(label)
    clean_value = strip_enterprise_audit_suffixes(value)
    if not clean_value:
        return None
    if looks_like_punctuation_label(clean_label):
        return CANONICAL_REPRESENTATIVE_LABEL, clean_value
    normalized_label = norm_key(clean_label)
    canonical_label = ENTERPRISE_EXPORT_LABEL_ALIASES.get(normalized_label, clean_label)
    if is_enterprise_noise_label(canonical_label):
        return None
    return canonical_label, clean_value


def should_skip_enterprise_field(field_label: str) -> bool:
    normalized_label = norm_key(field_label)
    return normalized_label == norm_key("Tên doanh nghiệp viết bằng tiếng Việt")


def is_layout_fallback_table_code(table_code: str) -> bool:
    return "_layout_" in normalize_text(table_code).lower()


def is_generic_layout_column(column_name: str) -> bool:
    return bool(GENERIC_LAYOUT_COLUMN_RE.fullmatch(normalize_text(column_name)))


def is_no_data_message(value: str) -> bool:
    normalized_value = norm_key(value)
    return any(
        normalized_hint and normalized_hint in normalized_value
        for normalized_hint in (norm_key(hint) for hint in NO_DATA_HINTS)
    )


def is_layout_title_row(value: str) -> bool:
    normalized_value = norm_key(value)
    return normalized_value.startswith("2danhsachcanhbao") or normalized_value.startswith(
        "3danhsachthongbaovipham"
    )


def non_empty_values(values: list[str]) -> list[str]:
    return [normalize_text(value) for value in values if normalize_text(value)]


def is_duplicate_header_row(values: list[str], expected_headers: list[str]) -> bool:
    actual = [norm_key(value) for value in non_empty_values(values)]
    expected = [norm_key(header) for header in expected_headers if normalize_text(header)]
    return bool(actual) and actual[: len(expected)] == expected


def is_status_history_header_row(values: list[str]) -> bool:
    actual = [norm_key(value) for value in non_empty_values(values)]
    expected = [norm_key(header) for header in STATUS_HISTORY_HEADERS]
    return bool(actual) and actual[: len(expected)] == expected


def looks_like_status_history_data_row(values: list[str]) -> bool:
    cleaned = non_empty_values(values)
    if len(cleaned) < 2:
        return False
    return bool(re.fullmatch(r"\d+", cleaned[0]) and STATUS_HISTORY_ROW_RE.fullmatch(cleaned[1]))


def build_need_review_summary(review_counts: dict[str, int]) -> str:
    warning_count = int(review_counts.get("warning", 0))
    violation_count = int(review_counts.get("violation", 0))
    revocation_count = int(review_counts.get("revocation", 0))
    summary = (
        f"Cảnh báo (Warning): {warning_count} | "
        f"Vi phạm (Violation): {violation_count} | "
        f"Thu hồi (Revocation): {revocation_count}"
    )
    if (warning_count + violation_count + revocation_count) == 0:
        return f"OK | {summary}"
    return summary


def collect_detail_codes(
    rows: list[dict[str, Any]],
    *,
    company_key: str,
    code_key: str,
) -> dict[str, str]:
    company_codes: dict[str, list[str]] = {}
    for row in rows:
        company_code = normalize_text(str(row.get(company_key) or ""))
        if not company_code:
            continue
        message_value = normalize_text(str(row.get(MESSAGE_COLUMN_LABEL) or ""))
        if message_value and is_no_data_message(message_value):
            company_codes.setdefault(company_code, [])
            continue
        code_value = normalize_text(str(row.get(code_key) or ""))
        if not code_value:
            continue
        bucket = company_codes.setdefault(company_code, [])
        if code_value not in bucket:
            bucket.append(code_value)
    return {
        company_code: "\n".join(codes) for company_code, codes in company_codes.items() if codes
    }


def collect_detail_messages(
    rows: list[dict[str, Any]],
    *,
    company_key: str,
) -> dict[str, str]:
    company_messages: dict[str, list[str]] = {}
    for row in rows:
        company_code = normalize_text(str(row.get(company_key) or ""))
        if not company_code:
            continue
        message_value = normalize_text(str(row.get(MESSAGE_COLUMN_LABEL) or ""))
        if not message_value or is_no_data_message(message_value):
            continue
        bucket = company_messages.setdefault(company_code, [])
        if message_value not in bucket:
            bucket.append(message_value)
    return {
        company_code: "\n".join(messages)
        for company_code, messages in company_messages.items()
        if messages
    }


def count_sheet_issues(
    rows: list[dict[str, Any]],
    *,
    company_key: str,
    issue_kind: str,
) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for row in rows:
        company_code = normalize_text(str(row.get(company_key) or ""))
        if not company_code:
            continue
        message_value = normalize_text(str(row.get(MESSAGE_COLUMN_LABEL) or ""))
        if message_value and is_no_data_message(message_value):
            counts.setdefault(company_code, {"warning": 0, "violation": 0, "revocation": 0})
            continue
        has_business_data = any(
            normalize_text(str(value or ""))
            for key, value in row.items()
            if key != company_key and key != MESSAGE_COLUMN_LABEL
        )
        if not has_business_data and not message_value:
            continue
        counts.setdefault(company_code, {"warning": 0, "violation": 0, "revocation": 0})
        counts[company_code][issue_kind] += 1
    return counts


def merge_review_counts(*count_maps: dict[str, dict[str, int]]) -> dict[str, dict[str, int]]:
    merged: dict[str, dict[str, int]] = {}
    for count_map in count_maps:
        for company_code, counts in count_map.items():
            bucket = merged.setdefault(
                company_code,
                {"warning": 0, "violation": 0, "revocation": 0},
            )
            for issue_kind, value in counts.items():
                bucket[issue_kind] += int(value or 0)
    return merged


def normalized_sort_text(value: Any) -> str:
    return norm_key(str(value or ""))


def review_attention_sort_key(review_counts: dict[str, int]) -> tuple[int, int, int, int, int]:
    warning_count = int(review_counts.get("warning", 0))
    violation_count = int(review_counts.get("violation", 0))
    revocation_count = int(review_counts.get("revocation", 0))
    total_count = warning_count + violation_count + revocation_count
    return (
        0 if total_count > 0 else 1,
        -revocation_count,
        -violation_count,
        -warning_count,
        -total_count,
    )


def post_inspection_status_sort_key(value: Any) -> tuple[int, str]:
    text = normalized_sort_text(value)
    if not text:
        return (9, "")
    if "vipham" in text and "khongco" not in text:
        return (0, text)
    if "canhbao" in text and "khongco" not in text:
        return (1, text)
    if "thuhoi" in text and "khongco" not in text:
        return (2, text)
    if "khongco" in text:
        return (8, text)
    return (5, text)


def lock_status_sort_key(value: Any) -> tuple[int, str]:
    text = normalized_sort_text(value)
    if not text:
        return (9, "")
    if text in {"co", "cokhoa", "true", "yes"}:
        return (0, text)
    if text in {"khong", "false", "no"}:
        return (1, text)
    return (5, text)


def enterprise_status_sort_key(value: Any) -> tuple[int, str]:
    text = normalized_sort_text(value)
    if not text:
        return (9, "")
    if "danghoatdong" in text:
        return (1, text)
    if "khongconhoatdong" in text:
        return (2, text)
    if any(token in text for token in ["giaithe", "sapnhap", "hopnhat", "bichia", "chuyendoi"]):
        return (3, text)
    return (5, text)


def export_sorting_settings() -> dict[str, Any]:
    return dict(load_export_user_config().get("sorting", {}))


def configured_enterprise_sort_order() -> list[str]:
    configured = export_sorting_settings().get("enterprise_overview_order", [])
    if not isinstance(configured, list):
        configured = []
    supported = {
        "lock_status",
        "post_inspection_status",
        "enterprise_status",
        "need_review_attention",
        "name_or_msdn",
    }
    cleaned = [str(item).strip() for item in configured if str(item).strip() in supported]
    if "name_or_msdn" not in cleaned:
        cleaned.append("name_or_msdn")
    if not cleaned:
        return ["lock_status", "post_inspection_status", "enterprise_status", "name_or_msdn"]
    return cleaned


def enterprise_business_sort_key(
    row: dict[str, Any],
    *,
    review_counts: dict[str, int],
) -> tuple[Any, ...]:
    name_value = normalize_text(
        str(row.get("Tên doanh nghiệp viết tắt") or row.get("Tên doanh nghiệp") or "")
    )
    company_code = normalize_text(str(row.get("Mã số doanh nghiệp") or ""))
    key_registry: dict[str, Any] = {
        "lock_status": lock_status_sort_key(row.get("Trạng thái khóa", "")),
        "post_inspection_status": post_inspection_status_sort_key(
            row.get("Trạng thái hậu kiểm", "")
        ),
        "enterprise_status": enterprise_status_sort_key(row.get("Trạng thái doanh nghiệp", "")),
        "need_review_attention": review_attention_sort_key(review_counts),
        "name_or_msdn": (normalized_sort_text(name_value), company_code),
    }
    return tuple(key_registry[key_name] for key_name in configured_enterprise_sort_order())


def sheet_row_sort_key(row: dict[str, Any]) -> tuple[str, ...]:
    return (
        normalized_sort_text(row.get("Hồ sơ nguồn", "")),
        normalized_sort_text(row.get("Mã cảnh báo", "")),
        normalized_sort_text(row.get("Mã vi phạm", "")),
        normalized_sort_text(row.get("Ngày giờ thay đổi trạng thái", "")),
        normalized_sort_text(row.get("Ngày bắt đầu thời hạn", "")),
        normalized_sort_text(row.get("Tiêu đề", "")),
        normalized_sort_text(row.get(MESSAGE_COLUMN_LABEL, "")),
    )


def sort_sheet_rows_by_company_order(
    sheet: dict[str, Any],
    *,
    company_order_by_code: dict[str, int],
) -> dict[str, Any]:
    rows = list(sheet.get("rows", []))
    if not rows:
        return sheet
    sorted_rows = sorted(
        rows,
        key=lambda row: (
            company_order_by_code.get(
                normalize_text(str(row.get("Mã số doanh nghiệp") or "")), 10**9
            ),
            sheet_row_sort_key(row),
        ),
    )
    updated_sheet = dict(sheet)
    updated_sheet["rows"] = sorted_rows
    return updated_sheet


def build_clean_table_row(
    row_cells: list[dict[str, Any]],
    preferred_columns: list[str],
    *,
    sheet_kind: str,
) -> dict[str, str] | None:
    ordered_cells = sorted(
        row_cells,
        key=lambda item: (int(item.get("col_index") or 0), str(item.get("column_name") or "")),
    )
    values_in_order = [normalize_text(str(item.get("cell_value") or "")) for item in ordered_cells]
    cleaned_values = non_empty_values(values_in_order)
    if not cleaned_values:
        return None

    visible_columns = [column for column in preferred_columns if column != MESSAGE_COLUMN_LABEL]
    if is_duplicate_header_row(cleaned_values, visible_columns):
        return None
    if is_layout_title_row(cleaned_values[0]):
        return None

    if sheet_kind in {"warning", "violation"}:
        if is_status_history_header_row(cleaned_values):
            return None
        if looks_like_status_history_data_row(cleaned_values):
            return None

    if len(cleaned_values) == 1:
        return {MESSAGE_COLUMN_LABEL: cleaned_values[0]}

    row_by_named_column: dict[str, str] = {}
    for item in ordered_cells:
        column_name = normalize_text(str(item.get("column_name") or ""))
        cell_value = normalize_text(str(item.get("cell_value") or ""))
        if not cell_value or column_name in row_by_named_column:
            continue
        row_by_named_column[column_name] = cell_value

    result: dict[str, str] = {}

    if sheet_kind == "status_history":
        for index, header in enumerate(visible_columns):
            if index >= len(cleaned_values):
                break
            result[header] = cleaned_values[index]
        return result if any(normalize_text(value) for value in result.values()) else None

    matched_named_columns = any(column in row_by_named_column for column in visible_columns)
    if matched_named_columns:
        for header in visible_columns:
            header_value = row_by_named_column.get(header, "")
            if header_value:
                result[header] = header_value
    else:
        for index, header in enumerate(visible_columns):
            if index >= len(cleaned_values):
                break
            result[header] = cleaned_values[index]

    if sheet_kind in {"warning", "violation"}:
        ordered_result_values = [result.get(header, "") for header in visible_columns]
        if is_status_history_header_row(ordered_result_values):
            return None
        if looks_like_status_history_data_row(ordered_result_values):
            return None

    if not any(normalize_text(value) for value in result.values()):
        return {MESSAGE_COLUMN_LABEL: cleaned_values[0]}

    return result


def get_latest_run_ref(conn: sqlite3.Connection) -> str:
    row = conn.execute("""
        SELECT json_extract(payload_json, '$.run_ref') AS run_ref
        FROM portal_actions
        WHERE action_type = 'lookup_profile'
          AND COALESCE(json_extract(payload_json, '$.run_ref'), '') <> ''
        ORDER BY id DESC
        LIMIT 1
        """).fetchone()
    if not row or not row["run_ref"]:
        raise RuntimeError("Khong tim thay run_ref lookup_profile trong SQLite.")
    return str(row["run_ref"])


def fetch_action_rows(
    conn: sqlite3.Connection, latest_actions_sql: str, params: tuple[Any, ...] = ()
) -> list[sqlite3.Row]:
    return conn.execute(
        f"""
        WITH latest_actions AS (
            {latest_actions_sql}
        )
        SELECT
            la.company_id,
            la.portal_action_id,
            c.ma_so_dn,
            c.ten_dn,
            c.ten_viet_tat,
            c.trang_thai_doanh_nghiep,
            c.trang_thai_hau_kiem,
            c.trang_thai_khoa,
            c.last_seen_at,
            COALESCE(
                cpp.portal_ma_noi_bo,
                json_extract(pa.payload_json, '$.fields."Mã số nội bộ"'),
                ''
            ) AS portal_ma_noi_bo,
            COALESCE(
                cpp.portal_ma_so_dn,
                json_extract(pa.payload_json, '$.fields."Mã số doanh nghiệp"'),
                ''
            ) AS portal_ma_so_dn
        FROM latest_actions la
        JOIN portal_actions pa ON pa.id = la.portal_action_id
        JOIN companies c ON c.id = la.company_id
        LEFT JOIN company_portal_profiles cpp
            ON cpp.synced_by_action_id = la.portal_action_id
        ORDER BY c.ma_so_dn, la.portal_action_id
        """,
        params,
    ).fetchall()


def load_run_actions(conn: sqlite3.Connection, run_ref: str) -> list[sqlite3.Row]:
    rows = fetch_action_rows(
        conn,
        """
        SELECT
            company_id,
            MAX(id) AS portal_action_id
        FROM portal_actions
        WHERE action_type = 'lookup_profile'
          AND json_extract(payload_json, '$.run_ref') = ?
        GROUP BY company_id
        """,
        (run_ref,),
    )
    if not rows:
        raise RuntimeError(f"Khong tim thay du lieu cho run_ref={run_ref}")
    return rows


def load_latest_actions_all_companies(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    rows = fetch_action_rows(
        conn,
        """
        SELECT
            company_id,
            MAX(id) AS portal_action_id
        FROM portal_actions
        WHERE action_type = 'lookup_profile'
        GROUP BY company_id
        """,
    )
    if not rows:
        raise RuntimeError("Khong tim thay du lieu lookup_profile trong SQLite.")
    return rows


def load_latest_actions_for_company_ids(
    conn: sqlite3.Connection, company_ids: list[int]
) -> list[sqlite3.Row]:
    if not company_ids:
        return []
    placeholders = ",".join("?" for _ in company_ids)
    rows = fetch_action_rows(
        conn,
        f"""
        SELECT
            company_id,
            MAX(id) AS portal_action_id
        FROM portal_actions
        WHERE action_type = 'lookup_profile'
          AND company_id IN ({placeholders})
        GROUP BY company_id
        """,
        tuple(company_ids),
    )
    if not rows:
        raise RuntimeError("Khong tim thay du lieu current_state lookup_profile trong SQLite.")
    return rows


def ordered_columns(preferred: list[str], seen: list[str]) -> list[str]:
    result: list[str] = []
    for item in preferred:
        if item in seen and item not in result:
            result.append(item)
    for item in seen:
        if item not in result:
            result.append(item)
    return result


def build_enterprise_sheet(
    conn: sqlite3.Connection,
    action_rows: list[sqlite3.Row],
    *,
    review_summary_by_company: dict[str, dict[str, int]] | None = None,
    detail_summary_by_company: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    review_summary_by_company = review_summary_by_company or {}
    detail_summary_by_company = detail_summary_by_company or {}
    company_rows: OrderedDict[int, dict[str, Any]] = OrderedDict()
    action_ids: list[int] = []
    for row in action_rows:
        company_code = str(row["ma_so_dn"] or "")
        review_counts = review_summary_by_company.get(
            company_code,
            {"warning": 0, "violation": 0, "revocation": 0},
        )
        detail_summary = detail_summary_by_company.get(company_code, {})
        company_rows[int(row["company_id"])] = {
            ROW_NUMBER_COLUMN_LABEL: "",
            REVIEW_COLUMN_LABEL: build_need_review_summary(review_counts),
            WARNING_DETAIL_COLUMN_LABEL: detail_summary.get("warning", ""),
            VIOLATION_DETAIL_COLUMN_LABEL: detail_summary.get("violation", ""),
            REVOCATION_DETAIL_COLUMN_LABEL: detail_summary.get("revocation", ""),
            "Tên doanh nghiệp": row["ten_dn"],
            "Tên doanh nghiệp viết tắt": row["ten_viet_tat"] or "",
            "Mã số doanh nghiệp": company_code,
            "Trạng thái doanh nghiệp": row["trang_thai_doanh_nghiep"] or "",
            "Trạng thái hậu kiểm": row["trang_thai_hau_kiem"] or "",
            "Loại hình doanh nghiệp": "",
            "Thông tin Người đại diện pháp luật": "",
            "Số CCCD/ĐDCN": "",
            "Ngày/tháng/năm sinh": "",
            "Giới tính": "",
            "Địa chỉ thường trú": "",
            "Tỉnh, thành phố": "",
            "Quận, huyện": "",
            "Phường, xã": "",
            "Mã số nội bộ": row["portal_ma_noi_bo"] or "",
            "Trạng thái khóa": row["trang_thai_khoa"] or "",
            "Lịch sử trạng thái": "",
            "Lần cập nhật gần nhất": row["last_seen_at"] or "",
        }
        action_ids.append(int(row["portal_action_id"]))

    placeholders = ",".join("?" for _ in action_ids)
    fact_rows = conn.execute(
        f"""
        SELECT
            company_id,
            field_label,
            field_value,
            display_order
        FROM company_portal_detail_facts
        WHERE portal_action_id IN ({placeholders})
          AND branch_code = 'enterprise_information'
          AND COALESCE(field_value, '') <> ''
        ORDER BY company_id, display_order, id
        """,
        action_ids,
    ).fetchall()

    dynamic_seen: list[str] = []
    for fact in fact_rows:
        company_id = int(fact["company_id"])
        sanitized_fact = sanitize_enterprise_fact(
            str(fact["field_label"] or ""),
            str(fact["field_value"] or ""),
        )
        if sanitized_fact is None:
            continue
        field_label, field_value = sanitized_fact
        if should_skip_enterprise_field(field_label):
            continue
        if field_label not in dynamic_seen:
            dynamic_seen.append(field_label)
        company_row = company_rows[company_id]
        if not normalize_text(str(company_row.get(field_label, "") or "")):
            company_row[field_label] = field_value

    preferred = [
        ROW_NUMBER_COLUMN_LABEL,
        REVIEW_COLUMN_LABEL,
        WARNING_DETAIL_COLUMN_LABEL,
        VIOLATION_DETAIL_COLUMN_LABEL,
        REVOCATION_DETAIL_COLUMN_LABEL,
        "Tên doanh nghiệp",
        "Tên doanh nghiệp viết tắt",
        "Mã số doanh nghiệp",
        "Trạng thái doanh nghiệp",
        "Trạng thái hậu kiểm",
        "Trạng thái khóa",
        "Lịch sử trạng thái",
        "Lần cập nhật gần nhất",
        "Loại hình doanh nghiệp",
        "Thông tin Người đại diện pháp luật",
        "Số CCCD/ĐDCN",
        "Ngày/tháng/năm sinh",
        "Giới tính",
        "Địa chỉ thường trú",
        "Tỉnh, thành phố",
        "Quận, huyện",
        "Phường, xã",
        "Mã số nội bộ",
    ]
    columns = ordered_columns(
        preferred, list(company_rows[next(iter(company_rows))].keys()) + dynamic_seen
    )
    sorted_company_ids = sorted(
        company_rows.keys(),
        key=lambda company_id: enterprise_business_sort_key(
            company_rows[company_id],
            review_counts=review_summary_by_company.get(
                str(company_rows[company_id].get("Mã số doanh nghiệp") or ""),
                {"warning": 0, "violation": 0, "revocation": 0},
            ),
        ),
    )
    rows = []
    company_order_by_code: dict[str, int] = {}
    for row_number, company_id in enumerate(sorted_company_ids, start=1):
        row = company_rows[company_id]
        row[ROW_NUMBER_COLUMN_LABEL] = row_number
        company_order_by_code[normalize_text(str(row.get("Mã số doanh nghiệp") or ""))] = row_number
        rows.append({column: row.get(column, "") for column in columns})
    return {
        "sheet_name": "01_Ho_so_doanh_nghiep",
        "columns": columns,
        "rows": rows,
        "_company_order_by_code": company_order_by_code,
    }


def build_table_sheet(
    conn: sqlite3.Connection,
    action_rows: list[sqlite3.Row],
    *,
    sheet_name: str,
    table_like: str,
    preferred_columns: list[str],
    include_source_caption: bool = False,
    sheet_kind: str,
) -> dict[str, Any]:
    action_sort_codes = {
        int(row["portal_action_id"]): str(row["ma_so_dn"] or "") for row in action_rows
    }
    action_map = {
        int(row["portal_action_id"]): {
            "Mã số doanh nghiệp": row["ma_so_dn"],
            "Tên doanh nghiệp": row["ten_dn"],
            "Tên doanh nghiệp viết tắt": row["ten_viet_tat"] or "",
            "Mã số nội bộ": row["portal_ma_noi_bo"] or "",
        }
        for row in action_rows
    }
    action_ids = list(action_map.keys())
    placeholders = ",".join("?" for _ in action_ids)
    params = action_ids + [table_like]

    cell_rows = conn.execute(
        f"""
        SELECT
            portal_action_id,
            table_code,
            table_caption,
            row_index,
            col_index,
            column_name,
            cell_value
        FROM company_portal_table_cells
        WHERE portal_action_id IN ({placeholders})
          AND table_code LIKE ?
          AND row_index > 0
          AND is_header = 0
        ORDER BY portal_action_id, table_caption, table_code, row_index, col_index, id
        """,
        params,
    ).fetchall()

    grouped: OrderedDict[tuple[Any, ...], dict[str, Any]] = OrderedDict()
    table_codes_by_action: dict[int, set[str]] = {}
    for cell in cell_rows:
        portal_action_id = int(cell["portal_action_id"])
        table_code = str(cell["table_code"] or "")
        table_codes_by_action.setdefault(portal_action_id, set()).add(table_code)
        key = (
            portal_action_id,
            cell["table_caption"],
            table_code,
            cell["row_index"],
        )
        if key not in grouped:
            grouped[key] = {
                "portal_action_id": portal_action_id,
                "table_code": table_code,
                "table_caption": str(cell["table_caption"] or ""),
                "cells": [],
            }
        grouped[key]["cells"].append(
            {
                "col_index": int(cell["col_index"] or 0),
                "column_name": str(cell["column_name"] or "").strip() or "Giá trị",
                "cell_value": cell["cell_value"] or "",
            }
        )

    base_columns = [
        "Mã số doanh nghiệp",
        "Tên doanh nghiệp",
        "Tên doanh nghiệp viết tắt",
        "Mã số nội bộ",
    ]
    if include_source_caption:
        base_columns.append("Hồ sơ nguồn")

    cleaned_rows: list[dict[str, Any]] = []
    dynamic_seen: list[str] = []
    sorted_keys = sorted(
        grouped.keys(),
        key=lambda item: (
            action_sort_codes.get(int(item[0]), ""),
            str(item[1] or ""),
            str(item[2] or ""),
            int(item[3] or 0),
        ),
    )

    for key in sorted_keys:
        grouped_row = grouped[key]
        portal_action_id = int(grouped_row["portal_action_id"])
        table_code = str(grouped_row["table_code"] or "")
        action_table_codes = table_codes_by_action.get(portal_action_id, set())
        if is_layout_fallback_table_code(table_code) and any(
            not is_layout_fallback_table_code(code) for code in action_table_codes
        ):
            continue

        clean_row = build_clean_table_row(
            grouped_row["cells"],
            preferred_columns,
            sheet_kind=sheet_kind,
        )
        if clean_row is None:
            continue

        base_row = dict(action_map[portal_action_id])
        if include_source_caption:
            base_row["Hồ sơ nguồn"] = grouped_row["table_caption"] or ""
        row_payload = {**base_row, **clean_row}
        for column_name in clean_row:
            if column_name not in dynamic_seen:
                dynamic_seen.append(column_name)
        cleaned_rows.append(row_payload)

    columns = base_columns + ordered_columns(preferred_columns, dynamic_seen)
    rows = [{column: row.get(column, "") for column in columns} for row in cleaned_rows]
    return {
        "sheet_name": sheet_name,
        "columns": columns,
        "rows": rows,
    }


def build_export_payload(
    conn: sqlite3.Connection, run_ref: str, export_mode: str
) -> dict[str, Any]:
    effective_run_ref = run_ref or get_latest_run_ref(conn)
    if export_mode == "append":
        action_rows = load_latest_actions_all_companies(conn)
        source_scope = "all_latest_companies"
    else:
        action_rows = load_run_actions(conn, effective_run_ref)
        source_scope = "single_run_ref"
    current_state_action_rows = load_latest_actions_for_company_ids(
        conn, [int(row["company_id"]) for row in action_rows]
    )

    warning_sheet = build_table_sheet(
        conn,
        action_rows,
        sheet_name=WARNING_SHEET_NAME,
        table_like="warning_list%",
        preferred_columns=[
            "Mã cảnh báo",
            "Tiêu đề",
            "Ngày bắt đầu thời hạn",
            "Ngày kết thúc thời hạn",
            "Lý do/Yêu cầu báo cáo cụ thể",
            "Khoá doanh nghiệp",
            "Người tạo",
            "Tình trạng hồ sơ",
            MESSAGE_COLUMN_LABEL,
        ],
        sheet_kind="warning",
    )
    violation_sheet = build_table_sheet(
        conn,
        action_rows,
        sheet_name=VIOLATION_SHEET_NAME,
        table_like="violation_notice_list%",
        preferred_columns=[
            "Mã vi phạm",
            "Tiêu đề",
            "Ngày bắt đầu thời hạn",
            "Ngày kết thúc thời hạn",
            "Lý do/Yêu cầu báo cáo cụ thể",
            "Khoá doanh nghiệp",
            "Người tạo",
            "Tình trạng hồ sơ",
            MESSAGE_COLUMN_LABEL,
        ],
        sheet_kind="violation",
    )
    revocation_sheet = build_table_sheet(
        conn,
        action_rows,
        sheet_name=REVOCATION_SHEET_NAME,
        table_like="revocation_decision_list%",
        preferred_columns=[MESSAGE_COLUMN_LABEL],
        sheet_kind="message_only",
    )
    data_standardization_sheet = build_table_sheet(
        conn,
        action_rows,
        sheet_name=DATA_STANDARDIZATION_SHEET_NAME,
        table_like="data_standardization_list%",
        preferred_columns=[MESSAGE_COLUMN_LABEL],
        sheet_kind="message_only",
    )
    status_history_sheet = build_table_sheet(
        conn,
        action_rows,
        sheet_name=STATUS_HISTORY_SHEET_NAME,
        table_like="status_history%",
        preferred_columns=STATUS_HISTORY_HEADERS,
        include_source_caption=True,
        sheet_kind="status_history",
    )
    current_warning_sheet = build_table_sheet(
        conn,
        current_state_action_rows,
        sheet_name="__current_warning_review_only__",
        table_like="warning_list%",
        preferred_columns=[
            "Mã cảnh báo",
            "Tiêu đề",
            "Ngày bắt đầu thời hạn",
            "Ngày kết thúc thời hạn",
            "Lý do/Yêu cầu báo cáo cụ thể",
            "Khoá doanh nghiệp",
            "Người tạo",
            "Tình trạng hồ sơ",
            MESSAGE_COLUMN_LABEL,
        ],
        sheet_kind="warning",
    )
    current_violation_sheet = build_table_sheet(
        conn,
        current_state_action_rows,
        sheet_name="__current_violation_review_only__",
        table_like="violation_notice_list%",
        preferred_columns=[
            "Mã vi phạm",
            "Tiêu đề",
            "Ngày bắt đầu thời hạn",
            "Ngày kết thúc thời hạn",
            "Lý do/Yêu cầu báo cáo cụ thể",
            "Khoá doanh nghiệp",
            "Người tạo",
            "Tình trạng hồ sơ",
            MESSAGE_COLUMN_LABEL,
        ],
        sheet_kind="violation",
    )
    current_revocation_sheet = build_table_sheet(
        conn,
        current_state_action_rows,
        sheet_name="__current_revocation_review_only__",
        table_like="revocation_decision_list%",
        preferred_columns=[MESSAGE_COLUMN_LABEL],
        sheet_kind="message_only",
    )
    review_summary_by_company = merge_review_counts(
        count_sheet_issues(
            current_warning_sheet["rows"],
            company_key="Mã số doanh nghiệp",
            issue_kind="warning",
        ),
        count_sheet_issues(
            current_violation_sheet["rows"],
            company_key="Mã số doanh nghiệp",
            issue_kind="violation",
        ),
        count_sheet_issues(
            current_revocation_sheet["rows"],
            company_key="Mã số doanh nghiệp",
            issue_kind="revocation",
        ),
    )
    detail_summary_by_company: dict[str, dict[str, str]] = {}
    warning_codes_by_company = collect_detail_codes(
        warning_sheet["rows"],
        company_key="Mã số doanh nghiệp",
        code_key="Mã cảnh báo",
    )
    violation_codes_by_company = collect_detail_codes(
        violation_sheet["rows"],
        company_key="Mã số doanh nghiệp",
        code_key="Mã vi phạm",
    )
    revocation_details_by_company = collect_detail_messages(
        revocation_sheet["rows"],
        company_key="Mã số doanh nghiệp",
    )
    for company_code in set(
        list(warning_codes_by_company.keys())
        + list(violation_codes_by_company.keys())
        + list(revocation_details_by_company.keys())
    ):
        detail_summary_by_company[company_code] = {
            "warning": warning_codes_by_company.get(company_code, ""),
            "violation": violation_codes_by_company.get(company_code, ""),
            "revocation": revocation_details_by_company.get(company_code, ""),
        }
    enterprise_sheet = build_enterprise_sheet(
        conn,
        action_rows,
        review_summary_by_company=review_summary_by_company,
        detail_summary_by_company=detail_summary_by_company,
    )
    company_order_by_code = dict(enterprise_sheet.get("_company_order_by_code", {}))
    if bool(export_sorting_settings().get("detail_sheets_follow_overview_order", True)):
        warning_sheet = sort_sheet_rows_by_company_order(
            warning_sheet,
            company_order_by_code=company_order_by_code,
        )
        violation_sheet = sort_sheet_rows_by_company_order(
            violation_sheet,
            company_order_by_code=company_order_by_code,
        )
        revocation_sheet = sort_sheet_rows_by_company_order(
            revocation_sheet,
            company_order_by_code=company_order_by_code,
        )
        data_standardization_sheet = sort_sheet_rows_by_company_order(
            data_standardization_sheet,
            company_order_by_code=company_order_by_code,
        )
        status_history_sheet = sort_sheet_rows_by_company_order(
            status_history_sheet,
            company_order_by_code=company_order_by_code,
        )
    sheets = [
        enterprise_sheet,
        warning_sheet,
        violation_sheet,
        revocation_sheet,
        data_standardization_sheet,
        status_history_sheet,
    ]
    localized_sheets = [localize_sheet_for_user(sheet) for sheet in sheets]
    return {
        "run_ref": effective_run_ref,
        "export_mode": export_mode,
        "source_scope": source_scope,
        "sheet_count": len(localized_sheets),
        "company_count": len(action_rows),
        "sheets": localized_sheets,
    }


def main() -> int:
    configure_stdout()
    args = parse_args()
    db_path = Path(args.db_path).resolve()
    if not db_path.exists():
        raise FileNotFoundError(f"Missing SQLite DB: {db_path}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        payload = build_export_payload(conn, args.run_ref, args.export_mode)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
