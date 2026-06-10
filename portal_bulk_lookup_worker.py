"""Bulk portal lookup worker: import 500-1000 codes, search one-by-one on portal.

Why this worker exists:
- intake can contain many business codes (500-1000+)
- portal UI allows searching one code at a time
- this worker automates sequential search with trace/checkpoint/fallback

Usage:
    python portal_bulk_lookup_worker.py --input codes.xlsx --max-items 1000
    python portal_bulk_lookup_worker.py --input codes.csv --max-items 500 --delay-seconds 1.0
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any, Callable
from urllib.parse import urljoin

from collector_bot import CollectorBot, ProbeTarget
from portal_config import PortalConfig, load_portal_config
from runtime_manifest import build_manifest, utc_now_iso, write_manifest_files
from config.output_settings import runtime_output_dir
from sqlite_store import SQLiteStore
from workflow_runner import clean_row, parse_input_workflow

try:
    from playwright.sync_api import (
        BrowserContext,
        Error,
        Locator,
        Page,
        TimeoutError,
        sync_playwright,
    )
except ModuleNotFoundError as exc:  # pragma: no cover
    raise RuntimeError("Playwright is not installed. Run setup.bat first.") from exc

LOGIN_USER_SELECTOR = "#Username"
LOGIN_PASSWORD_SELECTOR = "#Password"
LOGIN_SUBMIT_SELECTOR = "input.btn.btn-blue[type='submit']"
BUSINESS_TAB_SELECTOR = "div.btn-ent.btn-item"
BUSINESS_MODULE_PATH = "/Home/IndexEnt"
MIN_CONTROLLED_RETRIES = 3
DEFAULT_MAX_RETRIES = 3
MAX_ALLOWED_RETRIES = 5
RETRY_STRATEGY = "restart_from_safe_root_then_replay_forward"
NAVIGATION_RETRY_ATTEMPTS = 5
NAVIGATION_RETRY_DELAY_MS = 1200
DEFAULT_PARALLEL_TABS = 1
MAX_PARALLEL_TABS = 5
PARALLEL_TRIGGER_COUNT = 10
LATENCY_PROBE_TABS = 2
LATENCY_HIGH_MS = 2500
LATENCY_EXTRA_DELAY_SECONDS = 0.7
SEARCH_INPUT_SELECTORS = [
    "#GDTCodeSearch",
    "#EnterpriseNameSearch",
    "#EnterpriseCodeSearch",
    "#InvestorCerNumSearch",
]
DETAIL_SCROLL_PAUSE_MS = 250
MAX_DETAIL_SCROLL_STEPS = 60
PORTAL_SECTION_DEFINITIONS = [
    {
        "section_code": "enterprise_information",
        "section_label": "Enterprise Information | THONG TIN DOANH NGHIEP (tren portal)",
        "section_label_en": "Enterprise Information",
        "section_label_vi": "THONG TIN DOANH NGHIEP (tren portal)",
        "section_kind": "fields",
        "aliases": [
            "thong tin doanh nghiep",
            "thongtindoanhnghiep",
            "enterprise information",
            "company information",
            "business information",
        ],
    },
    {
        "section_code": "status_history",
        "section_label": "Status History | Lich su trang thai",
        "section_label_en": "Status History",
        "section_label_vi": "Lich su trang thai",
        "section_kind": "history",
        "aliases": [
            "lich su trang thai",
            "status history",
        ],
    },
    {
        "section_code": "warning_list",
        "section_label": "Warning List | Danh sach canh bao (tren portal)",
        "section_label_en": "Warning List",
        "section_label_vi": "Danh sach canh bao (tren portal)",
        "section_kind": "table",
        "aliases": [
            "danh sach canh bao",
            "danhsachcanhbao",
            "canh bao",
            "warning list",
            "warnings",
        ],
    },
    {
        "section_code": "violation_notice_list",
        "section_label": "Violation Notice List | Danh sach thong bao vi pham (tren portal)",
        "section_label_en": "Violation Notice List",
        "section_label_vi": "Danh sach thong bao vi pham (tren portal)",
        "section_kind": "table",
        "aliases": [
            "danh sach thong bao vi pham",
            "danhsachthongbaovipham",
            "thong bao vi pham",
            "vipham",
            "violation notice list",
            "violation notices",
        ],
    },
    {
        "section_code": "revocation_decision_list",
        "section_label": "Revocation Decision List | Danh sach quyet dinh thu hoi",
        "section_label_en": "Revocation Decision List",
        "section_label_vi": "Danh sach quyet dinh thu hoi",
        "section_kind": "table",
        "aliases": [
            "danh sach quyet dinh thu hoi",
            "danhsachquyetdinhthuhoi",
            "quyet dinh thu hoi",
            "thu hoi",
            "revocation decision list",
            "revocation decisions",
        ],
    },
    {
        "section_code": "data_standardization_list",
        "section_label": "Data Standardization List | Danh sach chuan hoa du lieu",
        "section_label_en": "Data Standardization List",
        "section_label_vi": "Danh sach chuan hoa du lieu",
        "section_kind": "table",
        "aliases": [
            "danh sach chuan hoa du lieu",
            "danhsachchuanhoadulieu",
            "chuan hoa du lieu",
            "data standardization list",
            "data standardization",
        ],
    },
]
IMPORTANT_ENTERPRISE_FIELD_ALIASES = [
    "lich su vi pham",
    "lịch sử vi phạm",
]
STATUS_HISTORY_FIELD_ALIASES = [
    "lich su trang thai",
    "lá»‹ch sá»­ tráº¡ng thÃ¡i",
]
LAYOUT_AUDIT_NOTE_HINTS = [
    "doichieuvoithongtintu",
    "doi chieu voi thong tin tu",
    "đối chiếu với thông tin từ",
    "csdlqg",
]
REPRESENTATIVE_GROUP_HINTS = [
    "hovaten",
    "thongtinnguoiaidienphapluat",
    "thongtinnguoidaidienphapluat",
    "nguoiaidien",
    "nguoidaidien",
]
CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL = "Thông tin Người đại diện pháp luật"
ENTERPRISE_CANONICAL_LABEL_ALIASES = {
    "thongtinnguoiaidienphapluat": CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL,
    "thongtinnguoidaidienphapluat": CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL,
    "nguoidaidienphapluat": CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL,
    "nguoidaidientheophapluat": CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL,
}
ENTERPRISE_NOISE_LABEL_HINTS = [
    "doichieuvoithongtintu",
    "csdlqg",
    "theocongvan",
    "trongdoconoidung",
]
SECTION_NUMBER_FALLBACK_MAP = {
    "1": "enterprise_information",
    "2": "warning_list",
    "3": "violation_notice_list",
    "4": "revocation_decision_list",
    "5": "data_standardization_list",
}
NESTED_STATUS_HISTORY_HEADERS = [
    "STT",
    "Ngày giờ thay đổi trạng thái",
    "Trạng thái",
    "Người thay đổi tình trạng",
    "Ghi chú",
]


DETAIL_SCRAPE_SCRIPT = """
() => {
  const normalize = (value) => (value || "").replace(/\\s+/g, " ").trim();
  const rawLines = (value) => (value || "")
    .split(/\\n+/)
    .map((line) => normalize(line))
    .filter(Boolean);
  const isVisible = (el) => {
    if (!el) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden") return false;
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };
  const labelFor = (el) => {
    const id = el.getAttribute("id") || "";
    if (id) {
      const labels = Array.from(document.querySelectorAll("label"));
      const directLabel = labels.find((label) => label.getAttribute("for") === id);
      if (directLabel) return normalize(directLabel.innerText || directLabel.textContent);
    }
    const wrappingLabel = el.closest("label");
    if (wrappingLabel) return normalize(wrappingLabel.innerText || wrappingLabel.textContent);
    return normalize(
      el.getAttribute("aria-label")
        || el.getAttribute("placeholder")
        || el.getAttribute("name")
        || id
        || el.tagName
    );
  };
  const main = document.querySelector("#main")
    || document.querySelector("#create-form")
    || document.querySelector("section.panel-one-point")
    || document.querySelector(".container.body-content")
    || document.querySelector("main")
    || document.querySelector(".container-fluid")
    || document.querySelector("#content")
    || document.body;
  const contentRoot = document.querySelector("#create-form") || main;
  const elementTop = (el) => {
    const rect = el.getBoundingClientRect();
    return rect.top + window.scrollY;
  };
  const visibleText = contentRoot.innerText || main.innerText || document.body.innerText || "";
  const textLines = rawLines(visibleText).slice(0, 2000);
  const panelBlocks = Array.from(contentRoot.querySelectorAll("section.panel_custome"))
    .filter(isVisible)
    .slice(0, 40)
    .map((section, index) => {
      const rawText = section.innerText || section.textContent || "";
      const lines = rawLines(rawText);
      return {
        panel_index: index,
        section_id: section.getAttribute("id") || "",
        heading: lines[0] || "",
        body_lines: lines.slice(1),
        body_text: lines.slice(1).join(" | "),
        top: elementTop(section),
      };
    });
  const headingEntries = Array.from(
    contentRoot.querySelectorAll("h1,h2,h3,h4,h5,h6,legend,.panel-title,.card-title,.modal-title,.panel-heading,.title")
  )
    .filter(isVisible)
    .slice(0, 200)
    .map((el, index) => ({
      heading_index: index,
      tag: el.tagName.toLowerCase(),
      text: normalize(el.innerText || el.textContent),
      top: elementTop(el),
    }))
    .filter((item) => item.text);
  panelBlocks.forEach((panel) => {
    if (!panel.heading) return;
    headingEntries.push({
      heading_index: 1000 + panel.panel_index,
      tag: "section.panel_custome",
      text: panel.heading,
      top: panel.top,
    });
  });
  headingEntries.sort((a, b) => a.top - b.top);
  const headings = headingEntries.map(({ heading_index, tag, text }) => ({
    heading_index,
    tag,
    text,
  }));
  const nearestHeadingText = (el) => {
    const top = elementTop(el);
    let winner = "";
    let winnerDistance = Number.POSITIVE_INFINITY;
    headingEntries.forEach((entry) => {
      const distance = top - entry.top;
      if (distance >= -20 && distance < winnerDistance) {
        winner = entry.text;
        winnerDistance = distance;
      }
    });
    return winner;
  };
  const leafTextEntries = Array.from(main.querySelectorAll("*"))
    .filter(isVisible)
    .map((el) => {
      const text = normalize(el.innerText || el.textContent);
      if (!text) return null;
      const childHasOwnText = Array.from(el.children || []).some((child) => {
        if (!child || !isVisible(child)) return false;
        return normalize(child.innerText || child.textContent).length > 0;
      });
      if (childHasOwnText) return null;
      const rect = el.getBoundingClientRect();
      return {
        text,
        top: rect.top + window.scrollY,
        left: rect.left + window.scrollX,
      };
    })
    .filter(Boolean)
    .slice(0, 3000);
  const rowTolerance = 14;
  const groupedRows = [];
  leafTextEntries.forEach((entry) => {
    const target = groupedRows.find((row) => Math.abs(row.top - entry.top) <= rowTolerance);
    if (target) {
      target.items.push(entry);
      return;
    }
    groupedRows.push({
      top: entry.top,
      items: [entry],
    });
  });
  const layoutRows = groupedRows
    .sort((a, b) => a.top - b.top)
    .map((row, rowIndex) => {
      const items = row.items
        .sort((a, b) => a.left - b.left)
        .filter((item, itemIndex, allItems) => {
          return allItems.findIndex((candidate) => candidate.text === item.text) === itemIndex;
        });
      const rowText = items.map((item) => item.text).join(" | ");
      if (!rowText) return null;
      const fakeAnchor = {
        getBoundingClientRect: () => ({ top: row.top - window.scrollY }),
      };
      return {
        row_index: rowIndex,
        top: row.top,
        section_heading: nearestHeadingText(fakeAnchor),
        cells: items.map((item) => item.text),
        text: rowText,
      };
    })
    .filter((row) => row && row.cells.length > 0)
    .slice(0, 1000);
  const tables = Array.from(contentRoot.querySelectorAll("table"))
    .filter(isVisible)
    .slice(0, 80)
    .map((table, tableIndex) => {
      const headers = Array.from(table.querySelectorAll("thead th"))
        .map((cell) => normalize(cell.innerText || cell.textContent))
        .filter(Boolean);
      const rows = Array.from(table.querySelectorAll("tr"))
        .map((row, rowIndex) => {
          const cells = Array.from(row.querySelectorAll("th,td"))
            .map((cell) => normalize(cell.innerText || cell.textContent));
          return { row_index: rowIndex, cells };
        })
        .filter((row) => row.cells.some(Boolean));
      return {
        table_index: tableIndex,
        caption: normalize(table.caption && table.caption.innerText),
        section_heading: nearestHeadingText(table),
        headers,
        rows,
      };
    })
    .filter((table) => table.rows.length > 0);
  const formInputs = Array.from(contentRoot.querySelectorAll("input,textarea,select"))
    .filter((el) => isVisible(el))
    .slice(0, 300)
    .map((el, index) => {
      const tag = el.tagName.toLowerCase();
      const value = tag === "select"
        ? normalize(el.options[el.selectedIndex] && el.options[el.selectedIndex].text)
        : normalize(el.value || el.getAttribute("value") || "");
      return {
        field_index: index,
        tag,
        type: el.getAttribute("type") || "",
        label: labelFor(el),
        value,
        id: el.getAttribute("id") || "",
        name: el.getAttribute("name") || "",
        section_heading: nearestHeadingText(el),
      };
    })
    .filter((item) => item.label || item.value || item.id || item.name);
  const detailLabelPairs = Array.from(contentRoot.querySelectorAll(".label-info-input"))
    .filter(isVisible)
    .slice(0, 500)
    .map((labelEl, index) => {
      const label = normalize(labelEl.innerText || labelEl.textContent);
      if (!label) return null;
      const rowContainer = labelEl.closest(".col-md-12, .row, li, div") || labelEl.parentElement;
      const candidates = Array.from(
        (rowContainer || contentRoot).querySelectorAll(".label-detail, a, span, p")
      )
        .filter(isVisible)
        .map((el) => normalize(el.innerText || el.textContent))
        .filter((text) => text && text !== label && text !== ".");
      return {
        pair_index: index,
        label,
        value: candidates[0] || "",
        section_heading: nearestHeadingText(labelEl),
      };
    })
    .filter(Boolean);
  const keyValuePairs = [];
  tables.forEach((table) => {
    table.rows.forEach((row) => {
      if (row.cells.length === 2 && row.cells[0] && row.cells[1]) {
        keyValuePairs.push({
          source: "table_two_column",
          section: table.caption || `table_${table.table_index + 1}`,
          label: row.cells[0],
          value: row.cells[1],
        });
      }
    });
  });
  formInputs.forEach((item) => {
    if (item.label && item.value) {
      keyValuePairs.push({
        source: "form_input",
        section: "form_inputs",
        label: item.label,
        value: item.value,
      });
    }
  });
  detailLabelPairs.forEach((item) => {
    keyValuePairs.push({
      source: "detail_label_pair",
      section: item.section_heading || "enterprise_information",
      label: item.label,
      value: item.value,
    });
  });
  textLines.forEach((line, lineIndex) => {
    const match = line.match(/^(.{2,100}?)[\\:\\：]\\s*(.+)$/);
    if (match) {
      keyValuePairs.push({
        source: "text_line",
        section: "visible_text",
        line_index: lineIndex,
        label: normalize(match[1]),
        value: normalize(match[2]),
      });
    }
  });
  return {
    title: document.title || "",
    url: window.location.href,
    scraped_at_client: new Date().toISOString(),
    full_text: visibleText,
    text_lines: textLines,
    headings,
    panel_blocks: panelBlocks,
    tables,
    layout_rows: layoutRows,
    detail_label_pairs: detailLabelPairs,
    form_inputs: formInputs,
    key_value_pairs: keyValuePairs.slice(0, 2000),
    metrics: {
      text_line_count: textLines.length,
      heading_count: headings.length,
      panel_block_count: panelBlocks.length,
      table_count: tables.length,
      layout_row_count: layoutRows.length,
      detail_label_pair_count: detailLabelPairs.length,
      form_input_count: formInputs.length,
      key_value_pair_count: keyValuePairs.length,
      scroll_height: Math.max(
        document.body.scrollHeight,
        document.documentElement.scrollHeight
      ),
    },
  };
}
"""


def configure_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def norm_key(value: str) -> str:
    lowered = (value or "").lower().strip()
    ascii_folded = unicodedata.normalize("NFKD", lowered).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "", ascii_folded)


def is_important_enterprise_field(label: str) -> bool:
    normalized_label = norm_key(label)
    alias_keys = [norm_key(alias) for alias in IMPORTANT_ENTERPRISE_FIELD_ALIASES]
    if normalized_label in alias_keys:
        return True
    return any(
        difflib.SequenceMatcher(a=normalized_label, b=alias_key).ratio() >= 0.7
        for alias_key in alias_keys
        if normalized_label and alias_key
    )


def is_status_history_field(label: str) -> bool:
    normalized_label = norm_key(label)
    alias_keys = [norm_key(alias) for alias in STATUS_HISTORY_FIELD_ALIASES]
    if normalized_label in alias_keys:
        return True
    return any(
        difflib.SequenceMatcher(a=normalized_label, b=alias_key).ratio() >= 0.7
        for alias_key in alias_keys
        if normalized_label and alias_key
    )


def is_layout_audit_note(value: str) -> bool:
    lowered_value = normalize_text(value).lower()
    if any(hint in lowered_value for hint in LAYOUT_AUDIT_NOTE_HINTS):
        return True
    normalized_value = norm_key(value)
    return any(hint in normalized_value for hint in LAYOUT_AUDIT_NOTE_HINTS)


def clean_enterprise_layout_value_parts(value_parts: list[str]) -> str:
    cleaned_parts = [normalize_text(part) for part in value_parts if normalize_text(part)]
    while cleaned_parts and is_layout_audit_note(cleaned_parts[-1]):
        cleaned_parts.pop()
    return " | ".join(cleaned_parts)


def clean_enterprise_field_value(value: str) -> str:
    cleaned_parts = [normalize_text(part) for part in normalize_text(value).split("|")]
    cleaned_parts = [part for part in cleaned_parts if part]
    while cleaned_parts and is_layout_audit_note(cleaned_parts[-1]):
        cleaned_parts.pop()
    return " | ".join(cleaned_parts)


def is_enterprise_noise_label(label: str) -> bool:
    clean_label = normalize_text(label)
    normalized_label = norm_key(clean_label)
    if not normalized_label:
        return True
    if normalized_label.startswith("theocongvan"):
        return True
    return any(hint in normalized_label for hint in ENTERPRISE_NOISE_LABEL_HINTS)


def canonicalize_enterprise_field_label(label: str, value: str = "") -> str | None:
    clean_label = normalize_text(label)
    if not clean_label:
        return None
    clean_value = clean_enterprise_field_value(value)
    if looks_like_punctuation_label(clean_label):
        return CANONICAL_ENTERPRISE_REPRESENTATIVE_LABEL if clean_value else None
    normalized_label = norm_key(clean_label)
    if not normalized_label:
        return None
    canonical_label = ENTERPRISE_CANONICAL_LABEL_ALIASES.get(normalized_label, clean_label)
    if is_enterprise_noise_label(canonical_label):
        return None
    return canonical_label


def build_bhs_code(ma_so_dn: str) -> str:
    return SQLiteStore.build_bhs_code(normalize_text(ma_so_dn))


def build_bhs_year_code(created_at: datetime | None = None) -> str:
    timestamp = created_at or datetime.now(timezone.utc)
    return SQLiteStore.build_bhs_year_code(timestamp)


def build_bhs_root_path_from_code(bhs_code: str) -> str:
    return f"bia_ho_so/{normalize_text(bhs_code)}"


def build_bhs_year_path_from_codes(bhs_code: str, bhs_year_code: str) -> str:
    return f"{build_bhs_root_path_from_code(bhs_code)}/{normalize_text(bhs_year_code)}"


def build_bhs_root_path(ma_so_dn: str) -> str:
    return build_bhs_root_path_from_code(build_bhs_code(ma_so_dn))


def classify_portal_section_name(value: str) -> dict[str, Any] | None:
    text_value = normalize_text(value)
    numeric_match = re.match(r"^(\d+)\s*[\.\-:]", text_value)
    if numeric_match:
        section_code = SECTION_NUMBER_FALLBACK_MAP.get(numeric_match.group(1))
        if section_code:
            for definition in PORTAL_SECTION_DEFINITIONS:
                if definition["section_code"] == section_code:
                    return definition
    normalized_value = norm_key(value)
    if not normalized_value:
        return None
    for definition in PORTAL_SECTION_DEFINITIONS:
        alias_candidates = [
            definition.get("section_code", ""),
            definition.get("section_label", ""),
            definition.get("section_label_en", ""),
            definition.get("section_label_vi", ""),
            *definition["aliases"],
        ]
        for alias in alias_candidates:
            if norm_key(alias) in normalized_value or normalized_value in norm_key(alias):
                return definition
    return None


def unique_texts_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        clean_value = normalize_text(value)
        if not clean_value or clean_value in seen:
            continue
        seen.add(clean_value)
        result.append(clean_value)
    return result


def clean_table_rows(headers: list[str], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    clean_headers = [normalize_text(header) for header in headers if normalize_text(header)]
    header_key = tuple(clean_headers)
    cleaned_rows: list[dict[str, Any]] = []

    for row in rows or []:
        cells = [normalize_text(cell) for cell in (row.get("cells") or [])]
        while cells and not cells[-1]:
            cells.pop()
        if not any(cells):
            continue
        if header_key and tuple(cells) == header_key:
            continue
        cleaned_rows.append(
            {
                "row_index": len(cleaned_rows) + 1,
                "cells": cells,
                "raw_row_index": row.get("row_index"),
                "raw_json": row,
            }
        )
    return cleaned_rows


def looks_like_punctuation_label(label: str) -> bool:
    clean_label = normalize_text(label)
    if not clean_label:
        return True
    return not any(character.isalnum() for character in clean_label)


def looks_like_nested_status_history_header(cells: list[str]) -> bool:
    clean_cells = [normalize_text(cell) for cell in cells if normalize_text(cell)]
    if len(clean_cells) < 3:
        return False
    expected = [norm_key(header) for header in NESTED_STATUS_HISTORY_HEADERS]
    candidate = [norm_key(cell) for cell in clean_cells[: len(expected)]]
    return candidate[:3] == expected[:3]


def find_nested_status_history_start(cells: list[str]) -> int | None:
    clean_cells = [normalize_text(cell) for cell in cells]
    expected = [norm_key(header) for header in NESTED_STATUS_HISTORY_HEADERS]
    limit = max(0, len(clean_cells) - len(expected) + 1)
    for index in range(limit):
        candidate = [norm_key(cell) for cell in clean_cells[index : index + len(expected)]]
        if candidate == expected:
            return index
    return None


def split_table_headers_with_nested_history(
    headers: list[str],
) -> tuple[list[str], list[str] | None]:
    clean_headers = unique_texts_preserve_order(headers)
    nested_start = find_nested_status_history_start(clean_headers)
    if nested_start is None:
        return clean_headers, None
    main_headers = clean_headers[:nested_start]
    nested_headers = clean_headers[nested_start : nested_start + len(NESTED_STATUS_HISTORY_HEADERS)]
    return main_headers, nested_headers or unique_texts_preserve_order(
        NESTED_STATUS_HISTORY_HEADERS
    )


def is_probable_nested_status_history_row(cells: list[str], nested_headers: list[str]) -> bool:
    clean_cells = [normalize_text(cell) for cell in cells]
    while clean_cells and not clean_cells[-1]:
        clean_cells.pop()
    if not clean_cells or len(clean_cells) > len(nested_headers):
        return False
    first_cell = clean_cells[0]
    if not re.fullmatch(r"\d+", first_cell):
        return False
    if len(clean_cells) < 2:
        return False
    return bool(re.fullmatch(r"\d{2}/\d{2}/\d{4}( \d{2}:\d{2}:\d{2})?", clean_cells[1]))


def split_table_rows_with_nested_history(
    rows: list[dict[str, Any]],
    *,
    section_code: str,
    table_code: str,
    table_label: str,
    table_caption: str,
    nested_headers: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    main_rows: list[dict[str, Any]] = []
    nested_tables: list[dict[str, Any]] = []
    active_nested_table: dict[str, Any] | None = None
    active_nested_row_keys: set[tuple[str, ...]] | None = None
    nested_headers = unique_texts_preserve_order(nested_headers or NESTED_STATUS_HISTORY_HEADERS)

    def flush_nested_table() -> None:
        nonlocal active_nested_row_keys, active_nested_table
        if active_nested_table and active_nested_table.get("rows"):
            nested_tables.append(active_nested_table)
        active_nested_table = None
        active_nested_row_keys = None

    def begin_nested_table(parent_row: dict[str, Any], *, row_suffix: int) -> None:
        nonlocal active_nested_row_keys, active_nested_table
        parent_cells = parent_row.get("cells") or []
        parent_anchor = (
            normalize_text(parent_cells[0] if parent_cells else "") or f"row_{row_suffix:04d}"
        )
        active_nested_table = {
            "table_code": f"status_history_{table_code}_{row_suffix:04d}",
            "table_label": "Status History | Lich su trang thai",
            "table_label_en": "Status History",
            "table_label_vi": "Lich su trang thai",
            "table_caption": f"Lich su trang thai | {parent_anchor}",
            "headers": nested_headers,
            "rows": [],
            "section_heading": table_caption,
            "table_source": "html_table_nested_history",
            "raw_json": {
                "parent_row": parent_row,
                "parent_section_code": section_code,
                "parent_table_code": table_code,
                "parent_table_label": table_label,
                "parent_table_caption": table_caption,
            },
        }
        active_nested_row_keys = set()

    def append_nested_row(cells: list[str], row: dict[str, Any]) -> None:
        row_key = tuple(cells)
        if (
            active_nested_table is None
            or active_nested_row_keys is None
            or row_key in active_nested_row_keys
        ):
            return
        active_nested_row_keys.add(row_key)
        active_nested_table["rows"].append(  # type: ignore[index]
            {
                "row_index": len(active_nested_table["rows"]) + 1,  # type: ignore[index]
                "cells": cells,
                "raw_row_index": row.get("raw_row_index"),
                "raw_json": row.get("raw_json") or row,
            }
        )

    for row in rows:
        cells = [normalize_text(cell) for cell in (row.get("cells") or [])]
        if not any(cells):
            continue

        if looks_like_nested_status_history_header(cells):
            if main_rows:
                if active_nested_table is None:
                    begin_nested_table(main_rows[-1], row_suffix=len(main_rows))
            continue

        nested_start = find_nested_status_history_start(cells)
        if nested_start is not None:
            flush_nested_table()
            main_cells = cells[:nested_start]
            if main_cells:
                parent_row = {
                    "row_index": len(main_rows) + 1,
                    "cells": main_cells,
                    "raw_row_index": row.get("raw_row_index"),
                    "raw_json": row.get("raw_json") or row,
                }
                main_rows.append(parent_row)
                begin_nested_table(parent_row, row_suffix=len(main_rows))
                nested_values = cells[nested_start + len(nested_headers) :]
                chunk_size = len(nested_headers)
                for chunk_start in range(0, len(nested_values), chunk_size):
                    chunk = nested_values[chunk_start : chunk_start + chunk_size]
                    while chunk and not normalize_text(chunk[-1]):
                        chunk.pop()
                    if not any(chunk):
                        continue
                    append_nested_row(chunk, row)
            continue

        if active_nested_table is not None and is_probable_nested_status_history_row(
            cells, nested_headers
        ):
            append_nested_row(cells, row)
            continue

        flush_nested_table()
        main_rows.append(
            {
                "row_index": len(main_rows) + 1,
                "cells": cells,
                "raw_row_index": row.get("raw_row_index"),
                "raw_json": row.get("raw_json") or row,
            }
        )

    flush_nested_table()
    return main_rows, nested_tables


def resolve_enterprise_layout_label(
    layout_rows: list[dict[str, Any]],
    current_index: int,
    cells: list[str],
) -> str:
    if len(cells) < 2:
        return cells[0] if cells else ""
    first_cell = normalize_text(cells[0])
    if not looks_like_punctuation_label(first_cell):
        return first_cell

    for previous_index in range(current_index - 1, -1, -1):
        previous_cells = [
            normalize_text(cell)
            for cell in (layout_rows[previous_index].get("cells") or [])
            if normalize_text(cell)
        ]
        if len(previous_cells) != 1:
            continue
        previous_label = previous_cells[0]
        if any(token in norm_key(previous_label) for token in REPRESENTATIVE_GROUP_HINTS):
            return previous_label

    for previous_index in range(current_index - 1, -1, -1):
        previous_cells = [
            normalize_text(cell)
            for cell in (layout_rows[previous_index].get("cells") or [])
            if normalize_text(cell)
        ]
        if not previous_cells:
            continue
        if len(previous_cells) == 1:
            previous_label = previous_cells[0]
            if any(token in norm_key(previous_label) for token in REPRESENTATIVE_GROUP_HINTS):
                return previous_label
        if len(previous_cells) >= 2 and not looks_like_punctuation_label(previous_cells[0]):
            return previous_cells[0]
    return first_cell


def section_has_table_source(section: dict[str, Any], table_source: str) -> bool:
    return any(table.get("table_source") == table_source for table in (section.get("tables") or []))


def build_portal_sections(detail_scrape: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    section_map: dict[str, dict[str, Any]] = {}

    def ensure_section(definition: dict[str, Any]) -> dict[str, Any]:
        existing = section_map.get(definition["section_code"])
        if existing is not None:
            return existing
        section = {
            "section_code": definition["section_code"],
            "section_label": definition["section_label"],
            "section_label_en": definition.get("section_label_en") or definition["section_code"],
            "section_label_vi": definition.get("section_label_vi") or definition["section_label"],
            "section_kind": definition["section_kind"],
            "matched_by": [],
            "fields": [],
            "tables": [],
            "_layout_tables": {},
        }
        section_map[definition["section_code"]] = section
        sections.append(section)
        return section

    for definition in PORTAL_SECTION_DEFINITIONS:
        ensure_section(definition)

    enterprise_definition = next(
        definition
        for definition in PORTAL_SECTION_DEFINITIONS
        if definition["section_code"] == "enterprise_information"
    )
    enterprise_section = ensure_section(enterprise_definition)
    status_history_definition = next(
        definition
        for definition in PORTAL_SECTION_DEFINITIONS
        if definition["section_code"] == "status_history"
    )
    status_history_section = ensure_section(status_history_definition)
    enterprise_seen: set[tuple[str, str]] = set()
    status_history_seen: set[tuple[str, str]] = set()
    enterprise_layout_seen: set[tuple[str, ...]] = set()

    for table in detail_scrape.get("tables") or []:
        source_name = table.get("caption") or table.get("section_heading") or ""
        definition = classify_portal_section_name(source_name)
        if definition is None:
            continue
        section = ensure_section(definition)
        section["matched_by"].append(source_name)
        table_index = int(table.get("table_index") or 0) + 1
        table_code = f"{definition['section_code']}_table_{table_index:04d}"
        table_label = definition["section_label"]
        table_label_en = definition.get("section_label_en") or definition["section_code"]
        table_label_vi = definition.get("section_label_vi") or definition["section_label"]
        table_caption = table.get("caption") or table.get("section_heading") or ""
        headers, nested_headers = split_table_headers_with_nested_history(
            table.get("headers") or []
        )
        rows = clean_table_rows(headers, table.get("rows") or [])
        rows, nested_tables = split_table_rows_with_nested_history(
            rows,
            section_code=definition["section_code"],
            table_code=table_code,
            table_label=table_label,
            table_caption=table_caption,
            nested_headers=nested_headers,
        )
        if not rows and not headers and not nested_tables:
            continue
        if rows or headers:
            section["tables"].append(
                {
                    "table_code": table_code,
                    "table_label": table_label,
                    "table_label_en": table_label_en,
                    "table_label_vi": table_label_vi,
                    "table_caption": table_caption,
                    "headers": headers,
                    "rows": rows,
                    "section_heading": table.get("section_heading") or "",
                    "table_source": "html_table",
                    "raw_json": table,
                }
            )
        if nested_tables:
            status_history_section["matched_by"].append(source_name or table_caption)
            status_history_section["tables"].extend(nested_tables)

    def add_enterprise_field(
        label: str,
        value: str,
        source: str,
        raw_json: dict[str, Any],
        *,
        allow_empty_value: bool = False,
    ) -> None:
        canonical_label = canonicalize_enterprise_field_label(label, value)
        clean_value = clean_enterprise_field_value(value)
        keep_empty = allow_empty_value or is_important_enterprise_field(
            canonical_label or normalize_text(label)
        )
        if not canonical_label or (not clean_value and not keep_empty):
            return
        if is_status_history_field(canonical_label):
            dedupe_key = (canonical_label, clean_value)
            if dedupe_key in status_history_seen:
                return
            status_history_seen.add(dedupe_key)
            status_history_section["matched_by"].append(canonical_label)
            field_index = len(status_history_section["fields"]) + 1
            status_history_section["fields"].append(
                {
                    "field_code": f"status_history_field_{field_index:04d}",
                    "field_label": canonical_label,
                    "field_value": clean_value,
                    "fact_source": source,
                    "raw_json": raw_json,
                }
            )
            return
        dedupe_key = (canonical_label, clean_value)
        if dedupe_key in enterprise_seen:
            return
        enterprise_seen.add(dedupe_key)
        field_index = len(enterprise_section["fields"]) + 1
        enterprise_section["fields"].append(
            {
                "field_code": f"enterprise_field_{field_index:04d}",
                "field_label": canonical_label,
                "field_value": clean_value,
                "fact_source": source,
                "raw_json": raw_json,
            }
        )

    def add_layout_table_row(
        section: dict[str, Any],
        definition: dict[str, Any],
        row: dict[str, Any],
    ) -> None:
        layout_tables = section.setdefault("_layout_tables", {})
        table = layout_tables.get("layout_0001")
        cells = [normalize_text(cell) for cell in (row.get("cells") or []) if normalize_text(cell)]
        if not cells:
            return
        if table is None:
            header_count = max(1, len(cells))
            headers = (
                ["message"]
                if header_count == 1
                else [f"col_{index:04d}" for index in range(1, header_count + 1)]
            )
            table = {
                "table_code": f"{definition['section_code']}_layout_0001",
                "table_label": definition["section_label"],
                "table_label_en": definition.get("section_label_en") or definition["section_code"],
                "table_label_vi": definition.get("section_label_vi") or definition["section_label"],
                "table_caption": row.get("section_heading") or definition["section_label_vi"],
                "headers": headers,
                "rows": [],
                "section_heading": row.get("section_heading") or "",
                "raw_json": {"source": "layout_rows"},
            }
            layout_tables["layout_0001"] = table
        header_count = max(len(table.get("headers") or []), len(cells))
        if header_count != len(table.get("headers") or []):
            table["headers"] = (
                ["message"]
                if header_count == 1
                else [f"col_{index:04d}" for index in range(1, header_count + 1)]
            )
        table["rows"].append(
            {
                "row_index": len(table["rows"]) + 1,
                "cells": cells,
                "source": "layout_row",
                "raw_json": row,
            }
        )

    for form_input in detail_scrape.get("form_inputs") or []:
        heading_name = form_input.get("section_heading") or ""
        definition = classify_portal_section_name(heading_name)
        if definition is not None and definition["section_code"] != "enterprise_information":
            continue
        if heading_name:
            enterprise_section["matched_by"].append(heading_name)
        add_enterprise_field(
            form_input.get("label") or form_input.get("name") or form_input.get("id") or "",
            form_input.get("value") or "",
            "form_input",
            form_input,
        )

    for pair in detail_scrape.get("key_value_pairs") or []:
        pair_section = pair.get("section") or ""
        definition = classify_portal_section_name(pair_section)
        if definition is not None and definition["section_code"] != "enterprise_information":
            continue
        if pair.get("source") == "table_two_column" and definition is not None:
            continue
        add_enterprise_field(
            pair.get("label") or "",
            pair.get("value") or "",
            pair.get("source") or "key_value_pair",
            pair,
        )

    panel_blocks = detail_scrape.get("panel_blocks") or []
    for panel in panel_blocks:
        heading_name = panel.get("heading") or ""
        definition = classify_portal_section_name(heading_name)
        if definition is None:
            continue
        section = ensure_section(definition)
        if heading_name:
            section["matched_by"].append(heading_name)
        if definition["section_code"] == "enterprise_information":
            continue
        if section_has_table_source(section, "html_table") or section_has_table_source(
            section, "panel_fallback"
        ):
            continue
        body_lines = [
            normalize_text(line) for line in (panel.get("body_lines") or []) if normalize_text(line)
        ]
        if not body_lines:
            continue
        section["tables"].append(
            {
                "table_code": f"{definition['section_code']}_fallback_0001",
                "table_label": definition["section_label"],
                "table_label_en": definition.get("section_label_en") or definition["section_code"],
                "table_label_vi": definition.get("section_label_vi") or definition["section_label"],
                "table_caption": heading_name,
                "headers": ["message"],
                "rows": [
                    {
                        "row_index": index,
                        "cells": [line],
                        "source": "panel_block_fallback",
                        "raw_json": panel,
                    }
                    for index, line in enumerate(body_lines, start=1)
                ],
                "section_heading": heading_name,
                "table_source": "panel_fallback",
                "raw_json": panel,
            }
        )

    layout_rows = detail_scrape.get("layout_rows") or []
    for layout_index, row in enumerate(layout_rows):
        heading_name = row.get("section_heading") or ""
        definition = classify_portal_section_name(heading_name)
        if definition is None:
            continue
        section = ensure_section(definition)
        if heading_name:
            section["matched_by"].append(heading_name)
        cells = [normalize_text(cell) for cell in (row.get("cells") or []) if normalize_text(cell)]
        if not cells:
            continue
        if definition["section_code"] == "enterprise_information":
            row_key = tuple(cells)
            if row_key in enterprise_layout_seen:
                continue
            enterprise_layout_seen.add(row_key)
            if len(cells) >= 2:
                field_value = clean_enterprise_layout_value_parts(cells[1:])
                if not field_value:
                    continue
                add_enterprise_field(
                    resolve_enterprise_layout_label(layout_rows, layout_index, cells),
                    field_value,
                    "layout_row",
                    row,
                )
            elif len(cells) == 1:
                add_enterprise_field(
                    cells[0],
                    "",
                    "layout_row_label_only",
                    row,
                    allow_empty_value=is_important_enterprise_field(cells[0]),
                )
            continue
        if section_has_table_source(section, "html_table") or section_has_table_source(
            section, "panel_fallback"
        ):
            continue
        if len(cells) == 1 and norm_key(cells[0]) == norm_key(heading_name):
            continue
        add_layout_table_row(section, definition, row)

    for section in sections:
        layout_tables = section.pop("_layout_tables", {})
        for table in layout_tables.values():
            table["table_source"] = "layout_fallback"
            section["tables"].append(table)
        section["matched_by"] = unique_texts_preserve_order(section.get("matched_by") or [])

    return sections


def looks_logged_in(page: Page) -> bool:
    if page.locator(BUSINESS_TAB_SELECTOR).count():
        return True
    title = (page.title() or "").lower()
    return "hau kiem" in title or "hậu kiểm" in title


def is_retryable_navigation_error(exc: Exception) -> bool:
    if isinstance(exc, TimeoutError):
        return True
    if isinstance(exc, Error):
        message = str(exc).lower()
        retry_tokens = (
            "err_network_changed",
            "err_connection_timed_out",
            "net::err_",
            "timeout",
            "timed_out",
            "connection reset",
            "connection aborted",
            "temporarily unavailable",
        )
        return any(token in message for token in retry_tokens)
    return False


def build_storage_profile(
    ma_so_dn: str,
    fields: dict[str, Any],
    *,
    bhs_code: str | None = None,
    bhs_year_code: str | None = None,
) -> dict[str, Any]:
    normalized_fields: dict[str, str] = {}
    for key, value in (fields or {}).items():
        norm = norm_key(key)
        text = normalize_text(str(value))
        if norm and text:
            normalized_fields[norm] = text

    def pick(*keys: str) -> str:
        for key in keys:
            value = normalized_fields.get(key)
            if value:
                return value
        return ""

    return {
        "business_record_layer": "bia_ho_so",
        "business_record_role": "enterprise_dossier_cover",
        "bia_ho_so_code": bhs_code or build_bhs_code(ma_so_dn),
        "bia_ho_so_year_code": bhs_year_code or build_bhs_year_code(),
        "cover_source_field": "ma_so_dn",
        "cover_source_value": ma_so_dn,
        "portal_ma_so_dn": pick("masodoanhnghiep") or ma_so_dn,
        "portal_ma_noi_bo": pick("masonoibo"),
        "ten_dn": pick("tendoanhnghiep"),
        "ten_viet_tat": pick("tendoanhnghiepviettat"),
        "trang_thai_doanh_nghiep": pick("trangthaidoanhnghiep"),
        "trang_thai_hau_kiem": pick("trangthaihaukiem"),
        "trang_thai_khoa": pick("trangthaikhoa"),
    }


def build_supabase_profile(
    ma_so_dn: str,
    fields: dict[str, Any],
    *,
    bhs_code: str | None = None,
    bhs_year_code: str | None = None,
) -> dict[str, Any]:
    """Backward-compatible alias while SQLite becomes the primary local target."""
    return build_storage_profile(
        ma_so_dn,
        fields,
        bhs_code=bhs_code,
        bhs_year_code=bhs_year_code,
    )


def with_profile_aliases(item: dict[str, Any], storage_profile: dict[str, Any]) -> dict[str, Any]:
    item["storage_profile"] = storage_profile
    item["supabase_profile"] = storage_profile
    return item


def build_detail_tree_nodes(
    ma_so_dn: str,
    detail_scrape: dict[str, Any],
    *,
    bhs_code: str | None = None,
    bhs_year_code: str | None = None,
) -> list[dict[str, Any]]:
    """Build a collapsible BHS ROOT -> detail BRANCH -> data LEAF tree."""
    resolved_bhs_code = bhs_code or build_bhs_code(ma_so_dn)
    resolved_bhs_year_code = bhs_year_code or build_bhs_year_code()
    root_path = build_bhs_root_path_from_code(resolved_bhs_code)
    year_path = build_bhs_year_path_from_codes(resolved_bhs_code, resolved_bhs_year_code)
    detail_branch_path = f"{year_path}/portal_detail_full_scrape"
    nodes: list[dict[str, Any]] = []
    display_order = 0

    def add_node(
        *,
        node_kind: str,
        node_code: str,
        node_label: str,
        node_value: Any = "",
        source_area: str = "",
        parent_ref: str = "",
        lineage_path: str,
        raw_json: Any = None,
        collapse_state: str = "collapsed",
        selector_hint: str = "",
    ) -> None:
        nonlocal display_order
        display_order += 1
        nodes.append(
            {
                "node_kind": node_kind,
                "node_code": node_code,
                "node_label": normalize_text(str(node_label)),
                "node_value": str(node_value or "").strip(),
                "source_area": source_area,
                "selector_hint": selector_hint,
                "display_order": display_order,
                "raw_json": raw_json or {},
                "collapse_state": collapse_state,
                "lineage_level": node_kind,
                "root_ref": resolved_bhs_code,
                "parent_ref": parent_ref,
                "lineage_path": lineage_path,
            }
        )

    add_node(
        node_kind="root",
        node_code=resolved_bhs_code,
        node_label=f"BIA HO SO {resolved_bhs_code}",
        source_area="bia_ho_so",
        lineage_path=root_path,
        raw_json={"ma_so_dn": ma_so_dn, "metrics": detail_scrape.get("metrics") or {}},
        collapse_state="expanded",
    )
    add_node(
        node_kind="branch",
        node_code=resolved_bhs_year_code,
        node_label=f"Nam khoi tao {resolved_bhs_year_code}",
        source_area="bia_ho_so_year",
        parent_ref=root_path,
        lineage_path=year_path,
        raw_json={"ma_so_dn": ma_so_dn, "bhs_year_code": resolved_bhs_year_code},
        collapse_state="collapsed",
    )
    add_node(
        node_kind="branch",
        node_code="portal_detail_full_scrape",
        node_label="Scrape toan bo thong tin tren trang chi tiet portal",
        source_area="portal_detail",
        parent_ref=year_path,
        lineage_path=detail_branch_path,
        raw_json={
            "url": detail_scrape.get("url"),
            "title": detail_scrape.get("title"),
            "metrics": detail_scrape.get("metrics") or {},
        },
        collapse_state="collapsed",
    )

    metadata_path = f"{detail_branch_path}/metadata"
    add_node(
        node_kind="branch",
        node_code="detail_metadata",
        node_label="Thong tin ky thuat cua trang chi tiet",
        source_area="detail_metadata",
        parent_ref=detail_branch_path,
        lineage_path=metadata_path,
        raw_json={"scraped_at_client": detail_scrape.get("scraped_at_client")},
    )
    for key in ["title", "url", "scraped_at_client"]:
        add_node(
            node_kind="leaf",
            node_code=f"metadata_{key}",
            node_label=key,
            node_value=detail_scrape.get(key) or "",
            source_area="detail_metadata",
            parent_ref=metadata_path,
            lineage_path=f"{metadata_path}/{key}",
            raw_json={"key": key, "value": detail_scrape.get(key) or ""},
            collapse_state="leaf",
        )

    full_text = str(detail_scrape.get("full_text") or "").strip()
    if full_text:
        visible_text_path = f"{detail_branch_path}/visible_text"
        add_node(
            node_kind="branch",
            node_code="visible_text",
            node_label="Toan bo text hien thi tren trang sau khi scroll",
            source_area="visible_text",
            parent_ref=detail_branch_path,
            lineage_path=visible_text_path,
        )
        add_node(
            node_kind="leaf",
            node_code="visible_text_full",
            node_label="full_text",
            node_value=full_text,
            source_area="visible_text",
            parent_ref=visible_text_path,
            lineage_path=f"{visible_text_path}/full_text",
            raw_json={"text_line_count": len(detail_scrape.get("text_lines") or [])},
            collapse_state="leaf",
        )

    heading_path = f"{detail_branch_path}/headings"
    headings = detail_scrape.get("headings") or []
    if headings:
        add_node(
            node_kind="branch",
            node_code="headings",
            node_label="Tieu de/khoi muc tren trang",
            source_area="headings",
            parent_ref=detail_branch_path,
            lineage_path=heading_path,
        )
        for index, heading in enumerate(headings, start=1):
            add_node(
                node_kind="leaf",
                node_code=f"heading_{index:04d}",
                node_label=heading.get("tag") or "heading",
                node_value=heading.get("text") or "",
                source_area="headings",
                parent_ref=heading_path,
                lineage_path=f"{heading_path}/heading_{index:04d}",
                raw_json=heading,
                collapse_state="leaf",
            )

    portal_sections_path = f"{detail_branch_path}/portal_sections"
    portal_sections = detail_scrape.get("portal_sections") or []
    direct_root_section_codes = {"status_history"}
    nested_portal_sections = [
        section
        for section in portal_sections
        if section.get("section_code") not in direct_root_section_codes
    ]
    if nested_portal_sections:
        add_node(
            node_kind="branch",
            node_code="portal_sections",
            node_label="Phan chia theo cac table nghiep vu tren portal",
            source_area="portal_sections",
            parent_ref=detail_branch_path,
            lineage_path=portal_sections_path,
        )
    if portal_sections:
        for section in portal_sections:
            section_code = section["section_code"]
            if section_code in direct_root_section_codes:
                section_parent_ref = detail_branch_path
                section_path = f"{detail_branch_path}/{section_code}"
            else:
                section_parent_ref = portal_sections_path
                section_path = f"{portal_sections_path}/{section_code}"
            add_node(
                node_kind="branch",
                node_code=section_code,
                node_label=section["section_label"],
                source_area=section_code,
                parent_ref=section_parent_ref,
                lineage_path=section_path,
                raw_json={
                    "section_kind": section.get("section_kind"),
                    "matched_by": section.get("matched_by") or [],
                },
            )
            for field in section.get("fields") or []:
                add_node(
                    node_kind="leaf",
                    node_code=field["field_code"],
                    node_label=field["field_label"],
                    node_value=field["field_value"],
                    source_area=section_code,
                    parent_ref=section_path,
                    lineage_path=f"{section_path}/{field['field_code']}",
                    raw_json=field,
                    collapse_state="leaf",
                )
            for table in section.get("tables") or []:
                table_path = f"{section_path}/{table['table_code']}"
                add_node(
                    node_kind="branch",
                    node_code=table["table_code"],
                    node_label=table.get("table_caption") or table["table_label"],
                    source_area=section_code,
                    parent_ref=section_path,
                    lineage_path=table_path,
                    raw_json={
                        "headers": table.get("headers") or [],
                        "matched_by": table.get("section_heading") or "",
                    },
                )
                for row_index, row in enumerate(table.get("rows") or [], start=1):
                    add_node(
                        node_kind="leaf",
                        node_code=f"{table['table_code']}_row_{row_index:04d}",
                        node_label=f"row_{row_index:04d}",
                        node_value=" | ".join(row.get("cells") or []),
                        source_area=section_code,
                        parent_ref=table_path,
                        lineage_path=f"{table_path}/row_{row_index:04d}",
                        raw_json=row,
                        collapse_state="leaf",
                    )

    return nodes


def load_codes(input_path: Path, max_items: int) -> list[str]:
    if input_path.suffix.lower() == ".txt":
        raw_codes = [line.strip() for line in input_path.read_text(encoding="utf-8").splitlines()]
    else:
        parsed = parse_input_workflow(input_path)
        raw_codes = [clean_row(row)["ma_so_dn"] for row in parsed.rows]

    seen: set[str] = set()
    result: list[str] = []
    for code in raw_codes:
        clean_code = normalize_text(code)
        if not clean_code or clean_code in seen:
            continue
        seen.add(clean_code)
        result.append(clean_code)
        if len(result) >= max_items:
            break
    return result


class PortalBulkLookupWorker:
    def __init__(
        self,
        config: PortalConfig,
        input_path: Path,
        output_dir: Path,
        max_items: int,
        delay_seconds: float,
        max_retries: int,
        parallel_tabs: int,
        skip_sqlite_write: bool,
        sqlite_write_mode: str | None,
    ) -> None:
        self.config = config
        self.input_path = input_path
        self.codes = load_codes(input_path, max_items=max_items)
        self.delay_seconds = max(0.0, delay_seconds)
        self.max_retries = min(MAX_ALLOWED_RETRIES, max(MIN_CONTROLLED_RETRIES, max_retries))
        self.retry_strategy = RETRY_STRATEGY
        self.parallel_tabs = min(MAX_PARALLEL_TABS, max(1, int(parallel_tabs)))
        if len(self.codes) <= PARALLEL_TRIGGER_COUNT:
            self.parallel_tabs = 1
        self.skip_sqlite_write = bool(skip_sqlite_write)
        self.sqlite_write_mode = SQLiteStore.resolve_write_mode(sqlite_write_mode)
        self.run_dir = output_dir / f"{utc_stamp()}_portal_bulk_lookup"
        self.run_dir.mkdir(parents=True, exist_ok=False)
        self.results_jsonl_path = self.run_dir / "results.jsonl"
        self.results_csv_path = self.run_dir / "results.csv"
        self.sqlite_ready_profiles_csv_path = self.run_dir / "sqlite_ready_profiles.csv"
        self.supabase_ready_profiles_csv_path = self.run_dir / "supabase_ready_profiles.csv"
        self.detail_tree_nodes_jsonl_path = self.run_dir / "detail_tree_nodes.jsonl"
        self.detail_leaf_nodes_csv_path = self.run_dir / "detail_leaf_nodes.csv"
        self.collector = CollectorBot(
            run_name="portal_bulk_lookup",
            base_dir=self.run_dir,
            probe_targets=[
                ProbeTarget(
                    name="portal",
                    url=self.config.portal_url,
                    verify_ssl=False,
                    max_retries=2,
                    retry_delay_seconds=0.3,
                )
            ],
            probe_interval_seconds=6.0,
            checkpoint_interval_seconds=5.0,
        )
        self.sqlite_store: SQLiteStore | None = None

    def run(self) -> dict[str, Any]:
        if not self.codes:
            raise RuntimeError("Input has no valid ma_so_dn.")

        self.collector.start()
        self.collector.record_phase(
            "phase_3",
            "Phase 3 - Cua so tra cuu portal",
            "started",
            5,
            f"Bulk lookup started with {len(self.codes)} code(s)",
        )
        results: list[dict[str, Any]] = []
        if self.skip_sqlite_write:
            with sync_playwright() as playwright:
                context = self._open_context(playwright)
                try:
                    page = context.pages[0] if context.pages else context.new_page()
                    self._login(page)
                    self._open_business_module(page)
                    self._probe_latency_with_two_tabs(context, page)

                    if self.parallel_tabs > 1:
                        results.extend(self._run_parallel_lanes(context, page, None))
                    else:
                        total = len(self.codes)
                        for index, code in enumerate(self.codes, start=1):
                            progress = min(95, 5 + int(index * 90 / max(1, total)))
                            self.collector.record_phase(
                                "phase_3",
                                "Phase 3 - Cua so tra cuu portal",
                                "running",
                                progress,
                                f"Processing {index}/{total}: {code}",
                            )
                            result = self._process_one_code(page, code, index=index, total=total)
                            self._persist_runtime_result(None, results, result)
                            if self.delay_seconds > 0:
                                page.wait_for_timeout(int(self.delay_seconds * 1000))
                finally:
                    context.close()
        else:
            with SQLiteStore() as sqlite_store:
                self.sqlite_store = sqlite_store
                with sync_playwright() as playwright:
                    context = self._open_context(playwright)
                    try:
                        page = context.pages[0] if context.pages else context.new_page()
                        self._login(page)
                        self._open_business_module(page)
                        self._probe_latency_with_two_tabs(context, page)

                        if self.parallel_tabs > 1:
                            results.extend(self._run_parallel_lanes(context, page, sqlite_store))
                        else:
                            total = len(self.codes)
                            for index, code in enumerate(self.codes, start=1):
                                progress = min(95, 5 + int(index * 90 / max(1, total)))
                                self.collector.record_phase(
                                    "phase_3",
                                    "Phase 3 - Cua so tra cuu portal",
                                    "running",
                                    progress,
                                    f"Processing {index}/{total}: {code}",
                                )
                                result = self._process_one_code(
                                    page, code, index=index, total=total
                                )
                                self._persist_runtime_result(sqlite_store, results, result)
                                if self.delay_seconds > 0:
                                    page.wait_for_timeout(int(self.delay_seconds * 1000))
                    finally:
                        context.close()
                self.sqlite_store = None

        self._write_results_csv(results)
        self._write_sqlite_ready_profiles_csv(results)
        self._write_supabase_ready_profiles_csv(results)
        self._write_detail_tree_files(results)
        summary = self._build_summary(results)
        (self.run_dir / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        write_manifest_files(
            self.run_dir,
            build_manifest(
                run_dir=self.run_dir,
                scrape_summary=summary,
                scrape_mode=(
                    "scrape_only" if self.skip_sqlite_write else "scrape_and_inline_sqlite_sync"
                ),
                input_file=str(self.input_path.resolve()),
                sqlite_sync={
                    "status": (
                        "deferred"
                        if self.skip_sqlite_write
                        else (
                            "completed"
                            if summary["sqlite_failed"] == 0
                            else "completed_with_failures"
                        )
                    ),
                    "last_synced_at": utc_now_iso(),
                    "sqlite_written": summary["sqlite_written"],
                    "sqlite_failed": summary["sqlite_failed"],
                    "sync_mode": (
                        "deferred_offline_sync" if self.skip_sqlite_write else "inline_worker_sync"
                    ),
                    "latest_summary_json": str((self.run_dir / "summary.json").resolve()),
                },
            ),
        )
        self.collector.record_phase(
            "phase_3",
            "Phase 3 - Cua so tra cuu portal",
            "completed",
            100,
            f"Completed: found={summary['found']} not_found={summary['not_found']} needs_review={summary['needs_review']}",
        )
        self.collector.stop(finalize=True)
        return summary

    def _resolve_bhs_code(self, ma_so_dn: str) -> str:
        if self.sqlite_store is not None:
            return self.sqlite_store.resolve_bhs_code(ma_so_dn)
        return build_bhs_code(ma_so_dn)

    def _resolve_bhs_root_path(self, ma_so_dn: str) -> str:
        return build_bhs_root_path_from_code(self._resolve_bhs_code(ma_so_dn))

    def _resolve_bhs_year_code(self, ma_so_dn: str) -> str:
        if self.sqlite_store is not None:
            return self.sqlite_store.resolve_bhs_year_code(ma_so_dn)
        return build_bhs_year_code()

    def _resolve_bhs_year_path(self, ma_so_dn: str) -> str:
        return build_bhs_year_path_from_codes(
            self._resolve_bhs_code(ma_so_dn),
            self._resolve_bhs_year_code(ma_so_dn),
        )

    def _persist_runtime_result(
        self,
        sqlite_store: SQLiteStore | None,
        results: list[dict[str, Any]],
        result: dict[str, Any],
    ) -> None:
        if sqlite_store is None:
            self._mark_runtime_result_skip_sqlite(result)
        else:
            self._write_result_to_sqlite(sqlite_store, result)
        results.append(result)
        self._append_result(result)

    def _run_parallel_lanes(
        self,
        context: BrowserContext,
        first_page: Page,
        sqlite_store: SQLiteStore | None,
    ) -> list[dict[str, Any]]:
        lane_count = min(self.parallel_tabs, len(self.codes), MAX_PARALLEL_TABS)
        self.collector.record_checkpoint(
            "parallel_lanes_enabled",
            "running",
            (
                f"lanes={lane_count}; trigger_count>{PARALLEL_TRIGGER_COUNT}; "
                "guard=verify_active_ma_so_dn_before_click"
            ),
            "phase_3",
        )
        pages = [first_page]
        while len(pages) < lane_count:
            page = context.new_page()
            self._open_business_module(page)
            pages.append(page)

        results: list[dict[str, Any]] = []
        total = len(self.codes)
        for chunk_start in range(0, total, lane_count):
            chunk = self.codes[chunk_start : chunk_start + lane_count]
            pending: list[tuple[Page, str, int, int]] = []
            for lane_id, code in enumerate(chunk, start=1):
                index = chunk_start + lane_id
                page = pages[lane_id - 1]
                progress = min(95, 5 + int(index * 90 / max(1, total)))
                self.collector.record_phase(
                    "phase_3",
                    "Phase 3 - Cua so tra cuu portal",
                    "running",
                    progress,
                    f"Lane {lane_id}/{lane_count} processing {index}/{total}: {code}",
                )
                self.collector.record_checkpoint(
                    "parallel_lane_assigned",
                    "running",
                    f"lane={lane_id}; code={code}; index={index}/{total}",
                    "phase_3",
                )
                self.collector.record_checkpoint(
                    "search_cycle_started",
                    "started",
                    f"{index}/{total} code={code} attempt=1 lane={lane_id}",
                    "phase_3",
                )
                pre_submit_error = self._submit_search(page, code, wait_after_submit=False)
                if pre_submit_error is not None:
                    retry_result = self._process_one_code(page, code, index=index, total=total)
                    self._persist_runtime_result(sqlite_store, results, retry_result)
                    continue
                pending.append((page, code, index, lane_id))

            for page, _code, _index, _lane_id in pending:
                page.wait_for_timeout(1800)

            for page, code, index, lane_id in pending:
                result = self._finish_submitted_search(page, code)
                if self._should_backstep_replay(result):
                    self.collector.record_checkpoint(
                        "parallel_lane_safe_retry_requested",
                        "retrying",
                        (
                            f"lane={lane_id}; code={code}; "
                            f"failed_step={result.get('failed_step')}"
                        ),
                        "phase_3",
                    )
                    result = self._process_one_code(page, code, index=index, total=total)
                else:
                    result["retry_attempt"] = result.get("retry_attempt") or 1
                    result["max_retries"] = result.get("max_retries") or self.max_retries
                    result["retry_strategy"] = result.get("retry_strategy") or self.retry_strategy
                    result.setdefault("retry_exhausted", False)
                result["parallel_lane_id"] = lane_id
                result["parallel_tabs"] = lane_count
                self._persist_runtime_result(sqlite_store, results, result)

            if self.delay_seconds > 0 and pending:
                pages[0].wait_for_timeout(int(self.delay_seconds * 1000))

        return results

    def _write_result_to_sqlite(self, sqlite_store: SQLiteStore, result: dict[str, Any]) -> None:
        try:
            company_id = sqlite_store.upsert_lookup_result(
                result,
                source_ref=str(self.input_path.resolve()),
                run_ref=self.run_dir.name,
                write_mode=self.sqlite_write_mode,
            )
            result["sqlite_write_status"] = "success"
            result["sqlite_company_id"] = company_id
            result["sqlite_storage_mode"] = self.sqlite_write_mode
            self.collector.record_checkpoint(
                "sqlite_lookup_result_written",
                "success",
                (
                    f"{result.get('ma_so_dn')}: company_id={company_id}; "
                    f"storage_mode={self.sqlite_write_mode}"
                ),
                "phase_3",
            )
        except Exception as exc:  # noqa: BLE001 - keep workflow alive with file fallback
            result["sqlite_write_status"] = "failed"
            result["sqlite_write_error"] = str(exc)
            result["sqlite_storage_mode"] = self.sqlite_write_mode
            self.collector.record_checkpoint(
                "sqlite_lookup_result_write_failed",
                "failed",
                f"{result.get('ma_so_dn')}: {exc}",
                "phase_3",
            )

    def _mark_runtime_result_skip_sqlite(self, result: dict[str, Any]) -> None:
        result["sqlite_write_status"] = "skipped_offline_sync"
        result["sqlite_company_id"] = ""
        result["sqlite_write_error"] = ""
        result["sqlite_storage_mode"] = self.sqlite_write_mode
        self.collector.record_checkpoint(
            "sqlite_lookup_result_deferred",
            "waiting",
            (
                f"{result.get('ma_so_dn')}: runtime raw saved; "
                "SQLite sync deferred to offline sync worker"
            ),
            "phase_3",
        )

    def _open_context(self, playwright: Any) -> BrowserContext:
        kwargs: dict[str, Any] = {
            "user_data_dir": str(self.config.profile_dir),
            "headless": False,
            "ignore_https_errors": True,
            "args": [
                "--start-maximized",
                "--ignore-certificate-errors",
                "--allow-insecure-localhost",
            ],
        }
        if self.config.browser_kind == "edge":
            kwargs["channel"] = "msedge"
        self.collector.record_checkpoint(
            "portal_browser_engine_selected",
            "success",
            (
                f"browser_kind={self.config.browser_kind}; "
                f"profile_dir={self.config.profile_dir}; "
                "single_context=true"
            ),
            "phase_3",
        )
        return playwright.chromium.launch_persistent_context(**kwargs)

    def _probe_latency_with_two_tabs(self, context: BrowserContext, first_page: Page) -> None:
        """Measure portal latency using two tabs inside the same browser context."""
        probe_pages = [first_page]
        while len(probe_pages) < LATENCY_PROBE_TABS:
            probe_pages.append(context.new_page())

        measurements: list[dict[str, Any]] = []
        for tab_index, page in enumerate(probe_pages, start=1):
            started = perf_counter()
            status = "success"
            message = ""
            try:
                self._goto_with_retry(
                    page,
                    self._business_module_url(),
                    checkpoint_name=f"latency_probe_tab_{tab_index}_route",
                    success_message_builder=lambda page=page: page.url,
                    attempts=2,
                    timeout_ms=15000,
                )
                page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception as exc:  # noqa: BLE001 - latency probe must not stop workflow
                status = "failed"
                message = str(exc)
            elapsed_ms = int((perf_counter() - started) * 1000)
            measurements.append(
                {
                    "tab": tab_index,
                    "status": status,
                    "latency_ms": elapsed_ms,
                    "url": page.url,
                    "message": message,
                }
            )

        extra_pages = probe_pages[1:]
        for page in extra_pages:
            try:
                page.close()
            except Exception:
                pass

        latencies = [item["latency_ms"] for item in measurements if item["status"] == "success"]
        avg_latency_ms = int(sum(latencies) / len(latencies)) if latencies else 0
        max_latency_ms = max(latencies) if latencies else 0
        if max_latency_ms >= LATENCY_HIGH_MS:
            self.parallel_tabs = 1
            self.delay_seconds = max(self.delay_seconds, LATENCY_EXTRA_DELAY_SECONDS)
            decision = (
                "high_latency_detected; force_parallel_tabs=1; "
                f"delay_seconds={self.delay_seconds}"
            )
        else:
            decision = "latency_ok; keep_current_parallel_policy"

        payload = {
            "probe_tabs": LATENCY_PROBE_TABS,
            "browser_kind": self.config.browser_kind,
            "avg_latency_ms": avg_latency_ms,
            "max_latency_ms": max_latency_ms,
            "decision": decision,
            "measurements": measurements,
        }
        (self.run_dir / "latency_probe.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        self.collector.record_checkpoint(
            "portal_latency_probe_two_tabs",
            "success" if latencies else "failed",
            json.dumps(payload, ensure_ascii=False),
            "phase_3",
        )

    def _login(self, page: Page) -> None:
        self._goto_with_retry(
            page,
            self.config.portal_url,
            checkpoint_name="portal_opened",
            success_message_builder=lambda: page.url,
        )
        self.collector.record_checkpoint("portal_opened", "success", page.url, "phase_3")

        if looks_logged_in(page):
            self.collector.record_checkpoint(
                "portal_login_completed", "success", "session_reused", "phase_3"
            )
            return

        if (
            page.locator(LOGIN_USER_SELECTOR).count()
            and page.locator(LOGIN_PASSWORD_SELECTOR).count()
        ):
            if self.config.portal_username:
                page.fill(LOGIN_USER_SELECTOR, self.config.portal_username)
            if self.config.portal_password:
                page.fill(LOGIN_PASSWORD_SELECTOR, self.config.portal_password)
            page.click(LOGIN_SUBMIT_SELECTOR)
            try:
                page.wait_for_load_state("domcontentloaded", timeout=12000)
            except TimeoutError:
                pass

        if not self._wait_logged_in(page, seconds=self.config.semi_auto_timeout_seconds):
            raise RuntimeError("Cannot confirm portal login state.")
        self.collector.record_checkpoint("portal_login_completed", "success", page.url, "phase_3")

    def _wait_logged_in(self, page: Page, seconds: float) -> bool:
        remaining_ms = int(max(1.0, seconds) * 1000)
        while remaining_ms > 0:
            if looks_logged_in(page):
                return True
            page.wait_for_timeout(500)
            remaining_ms -= 500
        return looks_logged_in(page)

    def _open_business_module(self, page: Page) -> None:
        if self._has_search_input(page):
            self.collector.record_checkpoint(
                "business_module_opened", "success", "already_open", "phase_3"
            )
            return

        if page.locator(BUSINESS_TAB_SELECTOR).count():
            page.click(BUSINESS_TAB_SELECTOR, timeout=15000)
            page.wait_for_timeout(1500)
            if self._has_search_input(page):
                self.collector.record_checkpoint(
                    "business_module_opened", "success", page.url, "phase_3"
                )
                return

        business_url = self._business_module_url()
        self.collector.record_checkpoint(
            "business_module_route_fallback_started",
            "running",
            business_url,
            "phase_3",
        )
        self._goto_with_retry(
            page,
            business_url,
            checkpoint_name="business_module_route_fallback",
            success_message_builder=lambda: page.url,
        )
        page.wait_for_timeout(1500)
        if self._has_search_input(page):
            self.collector.record_checkpoint(
                "business_module_opened",
                "success",
                f"route_fallback -> {page.url}",
                "phase_3",
            )
            return

        raise RuntimeError("Cannot open Doanh nghiep module.")

    def _goto_with_retry(
        self,
        page: Page,
        url: str,
        *,
        checkpoint_name: str,
        success_message_builder: Callable[[], str] | None = None,
        attempts: int = NAVIGATION_RETRY_ATTEMPTS,
        timeout_ms: int = 45000,
    ) -> None:
        last_exc: Exception | None = None
        total_attempts = max(1, int(attempts))
        for attempt in range(1, total_attempts + 1):
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                if attempt > 1:
                    success_message = success_message_builder() if success_message_builder else url
                    self.collector.record_checkpoint(
                        f"{checkpoint_name}_retry_recovered",
                        "success",
                        f"{url}: recovered on attempt={attempt}/{total_attempts} -> {success_message}",
                        "phase_3",
                    )
                return
            except Exception as exc:  # noqa: BLE001 - navigation retry guard
                last_exc = exc
                if attempt >= total_attempts or not is_retryable_navigation_error(exc):
                    break
                self.collector.record_checkpoint(
                    f"{checkpoint_name}_retrying",
                    "retrying",
                    f"{url}: attempt={attempt}/{total_attempts}, error={exc}",
                    "phase_3",
                )
                page.wait_for_timeout(NAVIGATION_RETRY_DELAY_MS * attempt)
        raise RuntimeError(f"Navigation failed for {url}: {last_exc}") from last_exc

    def _business_module_url(self) -> str:
        return urljoin(self.config.portal_url, BUSINESS_MODULE_PATH)

    def _has_search_input(self, page: Page) -> bool:
        try:
            return self._find_search_input(page) is not None
        except Exception:
            return False

    def _find_search_input(self, page: Page) -> Locator | None:
        selectors = [
            "#GDTCodeSearch",
            "xpath=//label[contains(., 'Mã số doanh nghiệp')]/following::input[1]",
            "xpath=//label[contains(., 'Ma so doanh nghiep')]/following::input[1]",
            "input[placeholder*='Mã số doanh nghiệp']",
            "input[placeholder*='Ma so doanh nghiep']",
            "input[name*='MaSoDoanhNghiep']",
            "input[id*='MaSoDoanhNghiep']",
            "input[placeholder*='Mã số cá nhân/doanh nghiệp']",
            "input[placeholder*='Ma so ca nhan/doanh nghiep']",
        ]
        for selector in selectors:
            locator = page.locator(selector).first
            if locator.count():
                return locator
        return None

    def _find_search_button(self, page: Page) -> Locator | None:
        selectors = [
            "button[onclick*='searchListEnterprise']",
            "button:has-text('Tìm kiếm')",
            "button:has-text('Tim kiem')",
            "input[value*='Tìm kiếm']",
            "input[value*='Tim kiem']",
            "input[type='submit']",
        ]
        for selector in selectors:
            locator = page.locator(selector).first
            if locator.count():
                return locator
        return None

    def _process_one_code(self, page: Page, code: str, index: int, total: int) -> dict[str, Any]:
        last_result: dict[str, Any] | None = None
        for attempt in range(1, self.max_retries + 2):
            if attempt > 1 and not self._restart_from_safe_root(page, code, attempt):
                result = self._result_error(
                    code,
                    "needs_review",
                    "safe root restart failed before replay",
                    retryable=False,
                    failed_step="safe_root_checkpoint_restored",
                )
                result["retry_attempt"] = attempt
                result["max_retries"] = self.max_retries
                result["retry_strategy"] = self.retry_strategy
                result["retry_exhausted"] = True
                return result

            result = self._process_one_code_once(
                page,
                code,
                index=index,
                total=total,
                attempt=attempt,
            )
            result["retry_attempt"] = attempt
            result["max_retries"] = self.max_retries
            result["retry_strategy"] = self.retry_strategy
            result.setdefault("retry_exhausted", False)

            if not self._should_backstep_replay(result):
                return result

            last_result = result
            if attempt > self.max_retries:
                result["retry_exhausted"] = True
                self.collector.record_checkpoint(
                    "safe_root_replay_exhausted",
                    "failed",
                    (
                        f"{code}: attempt={attempt}, "
                        f"failed_step={result.get('failed_step')}, "
                        f"message={result.get('message')}"
                    ),
                    "phase_3",
                )
                return result

            self.collector.record_checkpoint(
                "safe_root_replay_requested",
                "retrying",
                (
                    f"{code}: attempt={attempt}, "
                    f"failed_step={result.get('failed_step')}, "
                    f"message={result.get('message')}"
                ),
                "phase_3",
            )

        if last_result is None:
            return self._result_error(code, "needs_review", "unknown retry state")
        last_result["retry_exhausted"] = True
        return last_result

    def _process_one_code_once(
        self,
        page: Page,
        code: str,
        index: int,
        total: int,
        attempt: int,
    ) -> dict[str, Any]:
        self.collector.record_checkpoint(
            "search_cycle_started",
            "started",
            f"{index}/{total} code={code} attempt={attempt}",
            "phase_3",
        )
        pre_submit_error = self._submit_search(page, code, wait_after_submit=True)
        if pre_submit_error is not None:
            return pre_submit_error
        return self._finish_submitted_search(page, code)

    def _submit_search(
        self,
        page: Page,
        code: str,
        wait_after_submit: bool,
    ) -> dict[str, Any] | None:
        self._open_business_module(page)
        self._clear_search_inputs(page)
        input_locator = self._find_search_input(page)
        if input_locator is None:
            return self._result_error(
                code,
                "needs_review",
                "search input not found",
                failed_step="search_input_targeted",
            )

        try:
            input_locator.click()
            input_locator.fill("")
            input_locator.fill(code)
            actual_value = normalize_text(input_locator.input_value())
        except Exception as exc:  # noqa: BLE001 - retry gate must catch browser/UI failures
            return self._result_error(
                code,
                "needs_review",
                f"search input fill failed: {exc}",
                failed_step="search_input_filled",
            )

        if actual_value != code:
            return self._result_error(
                code,
                "needs_review",
                f"search input verification failed: expected={code}, actual={actual_value}",
                failed_step="search_input_verified",
            )
        self.collector.record_checkpoint("search_input_filled", "success", code, "phase_3")
        self.collector.record_checkpoint("search_input_verified", "success", code, "phase_3")

        button = self._find_search_button(page)
        if button is None:
            return self._result_error(
                code,
                "needs_review",
                "search button not found",
                failed_step="search_button_targeted",
            )
        try:
            button.click()
        except Exception as exc:  # noqa: BLE001 - retry gate must catch browser/UI failures
            return self._result_error(
                code,
                "needs_review",
                f"search submit click failed: {exc}",
                failed_step="search_submitted",
            )
        self.collector.record_checkpoint("search_submitted", "success", code, "phase_3")
        if wait_after_submit:
            page.wait_for_timeout(1800)
        return None

    def _finish_submitted_search(self, page: Page, code: str) -> dict[str, Any]:
        bhs_code = self._resolve_bhs_code(code)
        bhs_year_code = self._resolve_bhs_year_code(code)
        bhs_root_path = build_bhs_root_path_from_code(bhs_code)
        bhs_year_path = build_bhs_year_path_from_codes(bhs_code, bhs_year_code)
        try:
            table_data = self._read_result_table(page, expected_code=code)
        except Exception as exc:  # noqa: BLE001 - keep retry/fallback path alive
            return self._result_error(
                code,
                "needs_review",
                f"search result gate failed: {exc}",
                failed_step="search_result_gate",
            )
        if not table_data["has_rows"]:
            storage_profile = build_storage_profile(
                code,
                {},
                bhs_code=bhs_code,
                bhs_year_code=bhs_year_code,
            )
            self.collector.record_checkpoint(
                "search_result_not_found",
                "success",
                f"{code}: chua co thong tin, kiem tra lai",
                "phase_3",
            )
            return with_profile_aliases(
                {
                    "ma_so_dn": code,
                    "status": "not_found",
                    "message": "chua co thong tin, kiem tra lai",
                    "fields": {},
                    "detail_opened": False,
                    "retryable": False,
                    "failed_step": "",
                    "active_ma_so_dn": code,
                    "lineage_level": "root",
                    "root_ref": bhs_code,
                    "bhs_year_code": bhs_year_code,
                    "bhs_year_path": bhs_year_path,
                    "parent_ref": "",
                    "lineage_path": bhs_root_path,
                },
                storage_profile,
            )

        # Rule: when result exists, return all fields first, then click company name.
        all_fields = dict(table_data["first_row"])
        storage_profile = build_storage_profile(
            code,
            all_fields,
            bhs_code=bhs_code,
            bhs_year_code=bhs_year_code,
        )
        if not table_data.get("matched_expected_code"):
            self.collector.record_checkpoint(
                "search_result_code_mismatch",
                "failed",
                f"{code}: first/visible result row does not match active_ma_so_dn",
                "phase_3",
            )
            return with_profile_aliases(
                {
                    "ma_so_dn": code,
                    "status": "needs_review",
                    "message": "ket qua tim kiem khong khop ma so doanh nghiep dang xu ly",
                    "fields": all_fields,
                    "detail_opened": False,
                    "retryable": True,
                    "failed_step": "search_result_code_verified",
                    "active_ma_so_dn": code,
                    "lineage_level": "root",
                    "root_ref": bhs_code,
                    "bhs_year_code": bhs_year_code,
                    "bhs_year_path": bhs_year_path,
                    "parent_ref": "",
                    "lineage_path": bhs_root_path,
                },
                storage_profile,
            )
        self.collector.record_checkpoint("search_result_code_verified", "success", code, "phase_3")
        self.collector.record_checkpoint(
            "search_result_found",
            "success",
            f"{code}: fields={json.dumps(all_fields, ensure_ascii=False)}",
            "phase_3",
        )
        clicked_detail = self._click_company_name(
            page,
            table_data["table"],
            table_data["headers"],
            row_index=int(table_data.get("row_index") or 0),
        )
        if not clicked_detail:
            self.collector.record_checkpoint(
                "search_result_needs_review",
                "failed",
                f"{code}: cannot click company name from result row",
                "phase_3",
            )
            return with_profile_aliases(
                {
                    "ma_so_dn": code,
                    "status": "needs_review",
                    "message": "co ket qua nhung khong click duoc ten doanh nghiep",
                    "fields": all_fields,
                    "detail_opened": False,
                    "retryable": True,
                    "failed_step": "company_detail_opened",
                    "active_ma_so_dn": code,
                    "lineage_level": "root",
                    "root_ref": bhs_code,
                    "bhs_year_code": bhs_year_code,
                    "bhs_year_path": bhs_year_path,
                    "parent_ref": "",
                    "lineage_path": bhs_root_path,
                },
                storage_profile,
            )

        page.wait_for_timeout(1500)
        self.collector.record_checkpoint(
            "company_detail_opened", "success", f"{code}: {page.url}", "phase_3"
        )
        try:
            detail_scrape = self._scrape_company_detail_page(
                page,
                code,
                all_fields,
                bhs_code,
                bhs_year_code,
            )
        except Exception as exc:  # noqa: BLE001 - retry gate must protect incomplete detail scrape
            self.collector.record_checkpoint(
                "company_profile_scrape_failed",
                "failed",
                f"{code}: {exc}",
                "phase_3",
            )
            return with_profile_aliases(
                {
                    "ma_so_dn": code,
                    "status": "needs_review",
                    "message": f"mo duoc detail nhung scrape toan trang loi: {exc}",
                    "fields": all_fields,
                    "detail_opened": True,
                    "detail_summary": {
                        "title": normalize_text(page.title()),
                        "url": page.url,
                        "error": str(exc),
                    },
                    "detail_scrape": {},
                    "back_to_search": False,
                    "retryable": True,
                    "failed_step": "company_profile_scraped",
                    "active_ma_so_dn": code,
                    "lineage_level": "branch",
                    "root_ref": bhs_code,
                    "bhs_year_code": bhs_year_code,
                    "bhs_year_path": bhs_year_path,
                    "parent_ref": bhs_year_path,
                    "lineage_path": f"{bhs_year_path}/portal_detail_full_scrape",
                },
                storage_profile,
            )
        metrics = detail_scrape.get("metrics") or {}
        tree_nodes = detail_scrape.get("tree_nodes") or []
        detail_summary = {
            "title": normalize_text(page.title()),
            "url": page.url,
            "branch_count": sum(1 for node in tree_nodes if node.get("node_kind") == "branch"),
            "leaf_count": sum(1 for node in tree_nodes if node.get("node_kind") == "leaf"),
            "tree_node_count": len(tree_nodes),
            "scrape_metrics": metrics,
        }
        back_ok = self._back_to_search(page)
        return with_profile_aliases(
            {
                "ma_so_dn": code,
                "status": "found",
                "message": "co ket qua",
                "fields": all_fields,
                "detail_opened": True,
                "detail_summary": detail_summary,
                "detail_scrape": detail_scrape,
                "back_to_search": back_ok,
                "retryable": False,
                "failed_step": "",
                "active_ma_so_dn": code,
                "lineage_level": "branch",
                "root_ref": bhs_code,
                "bhs_year_code": bhs_year_code,
                "bhs_year_path": bhs_year_path,
                "parent_ref": bhs_year_path,
                "lineage_path": f"{bhs_year_path}/portal_detail_full_scrape",
            },
            storage_profile,
        )

    def _scrape_company_detail_page(
        self,
        page: Page,
        code: str,
        search_result_fields: dict[str, Any],
        bhs_code: str,
        bhs_year_code: str,
    ) -> dict[str, Any]:
        scroll_info = self._scroll_detail_page_from_top_to_bottom(page, code)
        raw_scrape = page.evaluate(DETAIL_SCRAPE_SCRIPT)
        if not isinstance(raw_scrape, dict):
            raw_scrape = {"raw_value": raw_scrape}
        raw_scrape["ma_so_dn"] = code
        raw_scrape["bia_ho_so_code"] = bhs_code
        raw_scrape["bia_ho_so_year_code"] = bhs_year_code
        raw_scrape["search_result_fields"] = search_result_fields
        raw_scrape["scroll_info"] = scroll_info
        raw_scrape["portal_sections"] = build_portal_sections(raw_scrape)
        tree_nodes = build_detail_tree_nodes(
            code,
            raw_scrape,
            bhs_code=bhs_code,
            bhs_year_code=bhs_year_code,
        )
        raw_scrape["tree_nodes"] = tree_nodes
        metrics = raw_scrape.setdefault("metrics", {})
        metrics["tree_node_count"] = len(tree_nodes)
        metrics["branch_count"] = sum(1 for node in tree_nodes if node.get("node_kind") == "branch")
        metrics["leaf_count"] = sum(1 for node in tree_nodes if node.get("node_kind") == "leaf")
        metrics["portal_section_count"] = len(raw_scrape.get("portal_sections") or [])
        self.collector.record_checkpoint(
            "company_profile_scraped",
            "success",
            (
                f"{code}: branches={metrics['branch_count']}; "
                f"leaves={metrics['leaf_count']}; scroll_steps={scroll_info['scroll_steps']}"
            ),
            "phase_3",
        )
        return raw_scrape

    def _scroll_detail_page_from_top_to_bottom(self, page: Page, code: str) -> dict[str, Any]:
        self.collector.record_checkpoint(
            "company_detail_scroll_started",
            "running",
            f"{code}: scroll from top to bottom before full scrape",
            "phase_3",
        )
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(DETAIL_SCROLL_PAUSE_MS)
        viewport_height = int(page.evaluate("() => window.innerHeight || 800"))
        step_size = max(300, int(viewport_height * 0.8))
        y_position = 0
        previous_height = 0
        current_height = int(
            page.evaluate(
                "() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)"
            )
        )
        scroll_steps = 0
        while scroll_steps < MAX_DETAIL_SCROLL_STEPS:
            page.evaluate("(y) => window.scrollTo(0, y)", y_position)
            page.wait_for_timeout(DETAIL_SCROLL_PAUSE_MS)
            scroll_steps += 1
            current_height = int(
                page.evaluate(
                    "() => Math.max("
                    "document.body.scrollHeight, document.documentElement.scrollHeight)"
                )
            )
            reached_bottom = y_position + viewport_height >= current_height
            height_stable = current_height == previous_height
            if reached_bottom and height_stable:
                break
            previous_height = current_height
            y_position += step_size

        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(DETAIL_SCROLL_PAUSE_MS)
        final_height = int(
            page.evaluate(
                "() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight)"
            )
        )
        self.collector.record_checkpoint(
            "company_detail_scroll_completed",
            "success",
            f"{code}: scroll_steps={scroll_steps}; scroll_height={final_height}",
            "phase_3",
        )
        return {
            "scroll_steps": scroll_steps,
            "scroll_height": final_height,
            "viewport_height": viewport_height,
            "strategy": "scroll_top_to_bottom_before_scrape",
        }

    def _read_result_table(self, page: Page, expected_code: str | None = None) -> dict[str, Any]:
        tables = page.locator("table")
        table_count = min(10, tables.count())
        for i in range(table_count):
            table = tables.nth(i)
            try:
                if not table.is_visible():
                    continue
            except Exception:
                continue
            rows = table.locator("tbody tr")
            if rows.count() <= 0:
                continue
            first_row = rows.first
            cells = first_row.locator("td")
            if cells.count() <= 0:
                continue

            headers = [normalize_text(item) for item in table.locator("thead th").all_inner_texts()]
            if not headers:
                headers = [f"col_{idx + 1}" for idx in range(cells.count())]

            first_row_map: dict[str, str] = {}
            matched_row_map: dict[str, str] | None = None
            matched_row_index = 0
            for row_index in range(rows.count()):
                row_cells = rows.nth(row_index).locator("td")
                row_values: list[str] = []
                for idx in range(row_cells.count()):
                    row_values.append(normalize_text(row_cells.nth(idx).inner_text()))
                row_map = {
                    headers[idx] if idx < len(headers) else f"col_{idx + 1}": row_values[idx]
                    for idx in range(len(row_values))
                }
                if row_index == 0:
                    first_row_map = row_map
                if expected_code and self._result_row_matches_code(row_map, expected_code):
                    matched_row_map = row_map
                    matched_row_index = row_index
                    break

            selected_row_map = matched_row_map or first_row_map
            return {
                "has_rows": True,
                "table": table,
                "headers": headers,
                "first_row": selected_row_map,
                "row_index": matched_row_index if matched_row_map else 0,
                "matched_expected_code": bool(expected_code and matched_row_map is not None),
            }
        return {
            "has_rows": False,
            "table": None,
            "headers": [],
            "first_row": {},
            "row_index": 0,
            "matched_expected_code": False,
        }

    def _result_row_matches_code(self, fields: dict[str, Any], expected_code: str) -> bool:
        expected_digits = re.sub(r"\D+", "", expected_code or "")
        if not expected_digits:
            return False
        for value in fields.values():
            value_digits = re.sub(r"\D+", "", str(value or ""))
            if value_digits and expected_digits in value_digits:
                return True
        return False

    def _click_company_name(
        self,
        page: Page,
        table: Locator | None,
        headers: list[str],
        row_index: int = 0,
    ) -> bool:
        if table is None:
            return False
        target_index = 0
        for idx, header in enumerate(headers):
            if "tendoanhnghiep" in norm_key(header):
                target_index = idx
                break
        row = table.locator("tbody tr").nth(max(0, row_index))
        cells = row.locator("td")
        if cells.count() <= target_index:
            target_index = 0
        target_cell = cells.nth(target_index)
        try:
            link = target_cell.locator("a").first
            if link.count():
                link.click(timeout=12000)
                return True
            target_cell.click(timeout=12000)
            return True
        except Exception:
            # Fallback: try click first row itself.
            try:
                row.click(timeout=12000)
                return True
            except Exception:
                return False

    def _back_to_search(self, page: Page) -> bool:
        try:
            self._goto_with_retry(
                page,
                self._business_module_url(),
                checkpoint_name="back_to_search_route",
            )
            page.wait_for_timeout(1200)
        except Exception:
            pass
        if self._has_search_input(page):
            self._clear_search_inputs(page)
            return True
        try:
            page.click(BUSINESS_TAB_SELECTOR, timeout=12000)
            page.wait_for_timeout(1200)
        except Exception:
            try:
                self._goto_with_retry(
                    page,
                    self._business_module_url(),
                    checkpoint_name="back_to_search_route",
                )
                page.wait_for_timeout(1200)
            except Exception:
                return False
        if self._has_search_input(page):
            return True

        try:
            self._goto_with_retry(
                page,
                self._business_module_url(),
                checkpoint_name="back_to_search_route",
            )
            page.wait_for_timeout(1200)
        except Exception:
            return False
        if self._has_search_input(page):
            self._clear_search_inputs(page)
            return True
        return False

    def _restart_from_safe_root(self, page: Page, code: str, attempt: int) -> bool:
        self.collector.record_checkpoint(
            "safe_root_restart_started",
            "running",
            f"{code}: attempt={attempt}; strategy={self.retry_strategy}",
            "phase_3",
        )
        try:
            self._goto_with_retry(
                page,
                self._business_module_url(),
                checkpoint_name="safe_root_route",
            )
            page.wait_for_timeout(1200)
        except Exception:
            pass

        if self._has_login_form(page):
            self.collector.record_checkpoint(
                "portal_session_expired",
                "retrying",
                f"{code}: session expired during retry attempt={attempt}",
                "phase_3",
            )
            try:
                self._login(page)
            except Exception as exc:
                self.collector.record_checkpoint(
                    "safe_root_checkpoint_restore_failed",
                    "failed",
                    f"{code}: login restore failed: {exc}",
                    "phase_3",
                )
                return False

        if not self._has_search_input(page):
            try:
                self._open_business_module(page)
            except Exception as exc:
                self.collector.record_checkpoint(
                    "safe_root_checkpoint_restore_failed",
                    "failed",
                    f"{code}: {exc}",
                    "phase_3",
                )
                return False

        if self._has_search_input(page):
            self._clear_search_inputs(page)
            self.collector.record_checkpoint(
                "safe_root_checkpoint_restored",
                "success",
                f"{code}: clean search form restored",
                "phase_3",
            )
            return True

        self.collector.record_checkpoint(
            "safe_root_checkpoint_restore_failed",
            "failed",
            f"{code}: search form not available after restart",
            "phase_3",
        )
        return False

    def _clear_search_inputs(self, page: Page) -> bool:
        cleared = False
        for selector in SEARCH_INPUT_SELECTORS:
            locator = page.locator(selector).first
            try:
                if locator.count() and locator.is_visible():
                    locator.fill("", timeout=2000)
                    cleared = True
            except Exception:
                continue
        if cleared:
            self.collector.record_checkpoint(
                "search_form_cleared",
                "success",
                "all known enterprise search inputs cleared",
                "phase_3",
            )
        return cleared

    def _has_login_form(self, page: Page) -> bool:
        return (
            page.locator(LOGIN_USER_SELECTOR).count() > 0
            and page.locator(LOGIN_PASSWORD_SELECTOR).count() > 0
        )

    def _should_backstep_replay(self, result: dict[str, Any]) -> bool:
        if result.get("status") != "needs_review":
            return False
        return bool(result.get("retryable", True))

    def _result_error(
        self,
        code: str,
        status: str,
        message: str,
        retryable: bool = True,
        failed_step: str = "unknown",
    ) -> dict[str, Any]:
        self.collector.record_checkpoint(
            "search_result_needs_review",
            "failed",
            f"{code}: failed_step={failed_step}; {message}",
            "phase_3",
        )
        bhs_code = self._resolve_bhs_code(code)
        bhs_year_code = self._resolve_bhs_year_code(code)
        storage_profile = build_storage_profile(
            code,
            {},
            bhs_code=bhs_code,
            bhs_year_code=bhs_year_code,
        )
        return with_profile_aliases(
            {
                "ma_so_dn": code,
                "status": status,
                "message": message,
                "fields": {},
                "detail_opened": False,
                "retryable": retryable,
                "failed_step": failed_step,
                "active_ma_so_dn": code,
                "lineage_level": "root",
                "root_ref": bhs_code,
                "bhs_year_code": bhs_year_code,
                "bhs_year_path": build_bhs_year_path_from_codes(bhs_code, bhs_year_code),
                "parent_ref": "",
                "lineage_path": build_bhs_root_path_from_code(bhs_code),
            },
            storage_profile,
        )

    def _append_result(self, item: dict[str, Any]) -> None:
        with self.results_jsonl_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")

    def _write_results_csv(self, items: list[dict[str, Any]]) -> None:
        headers = [
            "ma_so_dn",
            "status",
            "message",
            "detail_opened",
            "sqlite_write_status",
            "sqlite_company_id",
            "sqlite_write_error",
            "parallel_lane_id",
            "parallel_tabs",
            "portal_ma_so_dn",
            "portal_ma_noi_bo",
            "ten_dn",
            "ten_viet_tat",
            "trang_thai_doanh_nghiep",
            "trang_thai_hau_kiem",
            "trang_thai_khoa",
            "retry_attempt",
            "max_retries",
            "retry_strategy",
            "retry_exhausted",
            "failed_step",
            "retryable",
            "active_ma_so_dn",
            "fields_json",
            "storage_profile_json",
            "supabase_profile_json",
            "detail_summary_json",
            "detail_branch_count",
            "detail_leaf_count",
            "detail_tree_node_count",
            "lineage_level",
            "root_ref",
            "bhs_year_code",
            "bhs_year_path",
            "parent_ref",
            "lineage_path",
        ]
        with self.results_csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            for item in items:
                profile = item.get("storage_profile") or item.get("supabase_profile") or {}
                detail_summary = item.get("detail_summary") or {}
                writer.writerow(
                    {
                        "ma_so_dn": item.get("ma_so_dn"),
                        "status": item.get("status"),
                        "message": item.get("message"),
                        "detail_opened": bool(item.get("detail_opened")),
                        "sqlite_write_status": item.get("sqlite_write_status") or "",
                        "sqlite_company_id": item.get("sqlite_company_id") or "",
                        "sqlite_write_error": item.get("sqlite_write_error") or "",
                        "parallel_lane_id": item.get("parallel_lane_id") or "",
                        "parallel_tabs": item.get("parallel_tabs") or "",
                        "portal_ma_so_dn": profile.get("portal_ma_so_dn")
                        or item.get("ma_so_dn")
                        or "",
                        "portal_ma_noi_bo": profile.get("portal_ma_noi_bo") or "",
                        "ten_dn": profile.get("ten_dn") or "",
                        "ten_viet_tat": profile.get("ten_viet_tat") or "",
                        "trang_thai_doanh_nghiep": profile.get("trang_thai_doanh_nghiep") or "",
                        "trang_thai_hau_kiem": profile.get("trang_thai_hau_kiem") or "",
                        "trang_thai_khoa": profile.get("trang_thai_khoa") or "",
                        "retry_attempt": item.get("retry_attempt") or "",
                        "max_retries": item.get("max_retries") or "",
                        "retry_strategy": item.get("retry_strategy") or "",
                        "retry_exhausted": bool(item.get("retry_exhausted")),
                        "failed_step": item.get("failed_step") or "",
                        "retryable": bool(item.get("retryable", False)),
                        "active_ma_so_dn": item.get("active_ma_so_dn")
                        or item.get("ma_so_dn")
                        or "",
                        "fields_json": json.dumps(item.get("fields") or {}, ensure_ascii=False),
                        "storage_profile_json": json.dumps(
                            item.get("storage_profile") or {}, ensure_ascii=False
                        ),
                        "supabase_profile_json": json.dumps(
                            item.get("supabase_profile") or {}, ensure_ascii=False
                        ),
                        "detail_summary_json": json.dumps(detail_summary, ensure_ascii=False),
                        "detail_branch_count": detail_summary.get("branch_count") or "",
                        "detail_leaf_count": detail_summary.get("leaf_count") or "",
                        "detail_tree_node_count": detail_summary.get("tree_node_count") or "",
                        "lineage_level": item.get("lineage_level") or "",
                        "root_ref": item.get("root_ref") or "",
                        "bhs_year_code": item.get("bhs_year_code") or "",
                        "bhs_year_path": item.get("bhs_year_path") or "",
                        "parent_ref": item.get("parent_ref") or "",
                        "lineage_path": item.get("lineage_path") or "",
                    }
                )

    def _write_profile_csv(self, items: list[dict[str, Any]], output_path: Path) -> None:
        headers = [
            "ma_so_dn",
            "status",
            "bia_ho_so_code",
            "bia_ho_so_year_code",
            "portal_ma_so_dn",
            "business_record_layer",
            "business_record_role",
            "cover_source_field",
            "cover_source_value",
            "portal_ma_noi_bo",
            "ten_dn",
            "ten_viet_tat",
            "trang_thai_doanh_nghiep",
            "trang_thai_hau_kiem",
            "trang_thai_khoa",
            "source_ref",
            "sqlite_write_status",
            "sqlite_company_id",
            "lineage_level",
            "root_ref",
            "bhs_year_code",
            "bhs_year_path",
            "parent_ref",
            "lineage_path",
        ]
        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            for item in items:
                profile = item.get("storage_profile") or item.get("supabase_profile") or {}
                resolved_root_ref = (
                    item.get("root_ref")
                    or profile.get("bia_ho_so_code")
                    or build_bhs_code(str(item.get("ma_so_dn") or ""))
                )
                writer.writerow(
                    {
                        "ma_so_dn": item.get("ma_so_dn"),
                        "status": item.get("status"),
                        "bia_ho_so_code": profile.get("bia_ho_so_code") or resolved_root_ref,
                        "bia_ho_so_year_code": profile.get("bia_ho_so_year_code")
                        or item.get("bhs_year_code")
                        or "",
                        "portal_ma_so_dn": profile.get("portal_ma_so_dn") or item.get("ma_so_dn"),
                        "business_record_layer": profile.get("business_record_layer")
                        or "bia_ho_so",
                        "business_record_role": profile.get("business_record_role")
                        or "enterprise_dossier_cover",
                        "cover_source_field": profile.get("cover_source_field") or "ma_so_dn",
                        "cover_source_value": profile.get("cover_source_value")
                        or item.get("ma_so_dn"),
                        "portal_ma_noi_bo": profile.get("portal_ma_noi_bo") or "",
                        "ten_dn": profile.get("ten_dn") or "",
                        "ten_viet_tat": profile.get("ten_viet_tat") or "",
                        "trang_thai_doanh_nghiep": profile.get("trang_thai_doanh_nghiep") or "",
                        "trang_thai_hau_kiem": profile.get("trang_thai_hau_kiem") or "",
                        "trang_thai_khoa": profile.get("trang_thai_khoa") or "",
                        "source_ref": str(self.input_path.resolve()),
                        "sqlite_write_status": item.get("sqlite_write_status") or "",
                        "sqlite_company_id": item.get("sqlite_company_id") or "",
                        "lineage_level": item.get("lineage_level") or "root",
                        "root_ref": resolved_root_ref,
                        "bhs_year_code": item.get("bhs_year_code") or "",
                        "bhs_year_path": item.get("bhs_year_path") or "",
                        "parent_ref": item.get("parent_ref") or "",
                        "lineage_path": item.get("lineage_path")
                        or build_bhs_root_path_from_code(resolved_root_ref),
                    }
                )

    def _write_sqlite_ready_profiles_csv(self, items: list[dict[str, Any]]) -> None:
        self._write_profile_csv(items, self.sqlite_ready_profiles_csv_path)

    def _write_supabase_ready_profiles_csv(self, items: list[dict[str, Any]]) -> None:
        self._write_profile_csv(items, self.supabase_ready_profiles_csv_path)

    def _iter_detail_tree_nodes(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        nodes: list[dict[str, Any]] = []
        for item in items:
            detail_scrape = item.get("detail_scrape") or {}
            for node in detail_scrape.get("tree_nodes") or []:
                row = dict(node)
                row["ma_so_dn"] = item.get("ma_so_dn")
                row["status"] = item.get("status")
                row["sqlite_company_id"] = item.get("sqlite_company_id") or ""
                nodes.append(row)
        return nodes

    def _write_detail_tree_files(self, items: list[dict[str, Any]]) -> None:
        nodes = self._iter_detail_tree_nodes(items)
        with self.detail_tree_nodes_jsonl_path.open("w", encoding="utf-8") as file:
            for node in nodes:
                file.write(json.dumps(node, ensure_ascii=False) + "\n")

        headers = [
            "ma_so_dn",
            "status",
            "sqlite_company_id",
            "node_kind",
            "node_code",
            "node_label",
            "node_value",
            "source_area",
            "selector_hint",
            "display_order",
            "collapse_state",
            "root_ref",
            "parent_ref",
            "lineage_path",
            "raw_json",
        ]
        with self.detail_leaf_nodes_csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            for node in nodes:
                if node.get("node_kind") != "leaf":
                    continue
                writer.writerow(
                    {
                        "ma_so_dn": node.get("ma_so_dn") or "",
                        "status": node.get("status") or "",
                        "sqlite_company_id": node.get("sqlite_company_id") or "",
                        "node_kind": node.get("node_kind") or "",
                        "node_code": node.get("node_code") or "",
                        "node_label": node.get("node_label") or "",
                        "node_value": node.get("node_value") or "",
                        "source_area": node.get("source_area") or "",
                        "selector_hint": node.get("selector_hint") or "",
                        "display_order": node.get("display_order") or "",
                        "collapse_state": node.get("collapse_state") or "",
                        "root_ref": node.get("root_ref") or "",
                        "parent_ref": node.get("parent_ref") or "",
                        "lineage_path": node.get("lineage_path") or "",
                        "raw_json": json.dumps(node.get("raw_json") or {}, ensure_ascii=False),
                    }
                )

    def _build_summary(self, items: list[dict[str, Any]]) -> dict[str, Any]:
        found = sum(1 for item in items if item.get("status") == "found")
        not_found = sum(1 for item in items if item.get("status") == "not_found")
        needs_review = sum(1 for item in items if item.get("status") == "needs_review")
        sqlite_written = sum(1 for item in items if item.get("sqlite_write_status") == "success")
        sqlite_failed = sum(1 for item in items if item.get("sqlite_write_status") == "failed")
        sqlite_deferred = sum(
            1 for item in items if item.get("sqlite_write_status") == "skipped_offline_sync"
        )
        detail_nodes = self._iter_detail_tree_nodes(items)
        return {
            "input_file": str(self.input_path.resolve()),
            "total_requested": len(self.codes),
            "processed": len(items),
            "found": found,
            "not_found": not_found,
            "needs_review": needs_review,
            "sqlite_written": sqlite_written,
            "sqlite_failed": sqlite_failed,
            "sqlite_deferred": sqlite_deferred,
            "parallel_tabs": self.parallel_tabs,
            "sqlite_write_mode": "deferred_offline_sync" if self.skip_sqlite_write else "inline",
            "sqlite_storage_mode": self.sqlite_write_mode,
            "results_jsonl": str(self.results_jsonl_path.resolve()),
            "results_csv": str(self.results_csv_path.resolve()),
            "sqlite_ready_profiles_csv": str(self.sqlite_ready_profiles_csv_path.resolve()),
            "supabase_ready_profiles_csv": str(self.supabase_ready_profiles_csv_path.resolve()),
            "detail_tree_nodes_jsonl": str(self.detail_tree_nodes_jsonl_path.resolve()),
            "detail_leaf_nodes_csv": str(self.detail_leaf_nodes_csv_path.resolve()),
            "detail_tree_nodes": len(detail_nodes),
            "detail_leaf_nodes": sum(1 for node in detail_nodes if node.get("node_kind") == "leaf"),
            "run_dir": str(self.run_dir.resolve()),
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bulk import enterprise codes and lookup one-by-one on portal."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Input file path (.md/.csv/.tsv/.xlsx/.xls/.txt) containing ma_so_dn.",
    )
    parser.add_argument(
        "--max-items",
        type=int,
        default=1000,
        help="Max codes to process from input (default: 1000).",
    )
    parser.add_argument(
        "--delay-seconds",
        type=float,
        default=0.8,
        help="Delay between each code search (default: 0.8s).",
    )
    parser.add_argument(
        "--output-dir",
        default="",
        help="Base output directory. Default reads config/output/output_user_config.json runtime_root.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=DEFAULT_MAX_RETRIES,
        help=(
            "Max controlled safe-root replay retries per code. "
            "Project rule clamps this to 3-5 attempts (default: 3)."
        ),
    )
    parser.add_argument(
        "--parallel-tabs",
        type=int,
        default=DEFAULT_PARALLEL_TABS,
        help=(
            "Controlled concurrent browser tabs/pages for batches >10. "
            "Use 1 for safest sequential mode, 3 for stable pilot, max 5."
        ),
    )
    parser.add_argument(
        "--skip-sqlite-write",
        action="store_true",
        help=(
            "Scrape portal only and save runtime raw files. "
            "Use sync_portal_results_to_sqlite.py later to write/update SQLite."
        ),
    )
    parser.add_argument(
        "--sqlite-write-mode",
        choices=["append", "current_state"],
        default=None,
        help=(
            "SQLite storage mode. "
            "append = keep lookup history; current_state = keep only latest lookup snapshot per company."
        ),
    )
    return parser.parse_args()


def main() -> int:
    configure_stdout()
    args = parse_args()
    worker = PortalBulkLookupWorker(
        config=load_portal_config(),
        input_path=Path(args.input).resolve(),
        output_dir=Path(args.output_dir) if args.output_dir else runtime_output_dir("portal_bulk_lookup"),
        max_items=max(1, int(args.max_items)),
        delay_seconds=float(args.delay_seconds),
        max_retries=int(args.max_retries),
        parallel_tabs=int(args.parallel_tabs),
        skip_sqlite_write=bool(args.skip_sqlite_write),
        sqlite_write_mode=args.sqlite_write_mode,
    )
    summary = worker.run()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
