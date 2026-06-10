"""Naming helpers for portal artifacts, downloads, and post-save evidence."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from config.output_settings import company_output_dir


def clean_token(value: str) -> str:
    text = str(value or "").strip()
    if not text:
        return "UNKNOWN"
    safe = []
    for char in text:
        if char.isalnum():
            safe.append(char.upper())
        elif char in {"_", "-", "."}:
            safe.append(char)
        else:
            safe.append("_")
    normalized = "".join(safe).strip("_.-")
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized or "UNKNOWN"


def build_portal_artifact_name(
    *,
    root_code: str,
    artifact_code: str,
    ma_so_dn: str,
    extension: str,
    executed_at: datetime | None = None,
) -> str:
    """Build a user-facing artifact file name.

    Format:
    ROOT_CODE__ARTIFACT_CODE__DD.MM.YY__MSDN.ext
    """

    when = executed_at or datetime.now()
    day_stamp = when.strftime("%d.%m.%y")
    ext = extension if str(extension).startswith(".") else f".{extension}"
    ext = ext.lower()
    return (
        f"{clean_token(root_code)}__{clean_token(artifact_code)}__"
        f"{day_stamp}__{clean_token(ma_so_dn)}{ext}"
    )


def build_add_vio_print_pdf_name(
    *,
    case_code: str,
    basis_code: str,
    ma_so_dn: str,
    agency_code: str = "",
    executed_at: datetime | None = None,
) -> str:
    """Build the canonical post-save draft PDF name for ADD_VIO.

    User-facing format:
    DD.MM.YY_ADD_VIO_AGENCY_MSDN.pdf
    """

    return build_portal_print_pdf_name(
        operation_code="ADD_VIO",
        agency_code=agency_code,
        ma_so_dn=ma_so_dn,
        executed_at=executed_at,
    )


def build_portal_print_pdf_name(
    *,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    executed_at: datetime | None = None,
) -> str:
    """Build a post-save printable PDF name.

    Format:
    DD.MM.YY_OPERATION_AGENCY_MSDN.pdf

    Vietnamese guide:
    Ngay tao_noi dung thuc hien (ADD/DEL VP WR)_Co quan upload_MSDN.pdf
    """

    when = executed_at or datetime.now()
    day_stamp = when.strftime("%d.%m.%y")
    agency = clean_token(agency_code) if clean_text_like(agency_code) else "NO_AGENCY"
    return f"{day_stamp}_{clean_token(operation_code)}_" f"{agency}_{clean_token(ma_so_dn)}.pdf"


def build_portal_proposal_pdf_name(
    *,
    operation_code: str,
    agency_code: str,
    ma_so_dn: str,
    executed_at: datetime | None = None,
) -> str:
    """Build the leadership proposal sheet PDF name.

    Format:
    DX_DD.MM.YY_OPERATION_AGENCY_MSDN.pdf
    """

    when = executed_at or datetime.now()
    day_stamp = when.strftime("%d.%m.%y")
    agency = clean_token(agency_code) if clean_text_like(agency_code) else "NO_AGENCY"
    return f"DX_{day_stamp}_{clean_token(operation_code)}_{agency}_{clean_token(ma_so_dn)}.pdf"


def clean_text_like(value: str) -> str:
    return str(value or "").strip()


def build_portal_download_path(
    *,
    output_dir: str | Path,
    root_code: str,
    artifact_code: str,
    ma_so_dn: str,
    extension: str,
    executed_at: datetime | None = None,
) -> Path:
    folder = Path(output_dir)
    return folder / build_portal_artifact_name(
        root_code=root_code,
        artifact_code=artifact_code,
        ma_so_dn=ma_so_dn,
        extension=extension,
        executed_at=executed_at,
    )


def resolve_portal_pdf_output_path(
    *,
    phase_code: str,
    file_name: str,
    ma_so_dn: str,
    enterprise_name: str = "",
    short_name: str = "",
) -> Path:
    """Resolve the unified portal output path for a generated PDF."""

    output_dir = company_output_dir(
        phase_code=phase_code,
        ma_so_dn=ma_so_dn,
        enterprise_name=enterprise_name,
        short_name=short_name,
    )
    return output_dir / file_name
