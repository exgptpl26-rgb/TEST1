from __future__ import annotations

import re
import unicodedata
from typing import Any


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_header_token(value: Any) -> str:
    text = clean_text(value)
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text)
    return text.strip("_")


def find_headers_by_aliases(ws, alias_map: dict[str, tuple[str, ...]]) -> dict[str, int]:
    normalized_headers = {
        col: normalize_header_token(ws.cell(1, col).value)
        for col in range(1, ws.max_column + 1)
    }
    found: dict[str, int] = {}

    for key, aliases in alias_map.items():
        best_col = None
        best_score = -1
        normalized_aliases = [normalize_header_token(alias) for alias in aliases]

        for col, header_token in normalized_headers.items():
            if not header_token:
                continue
            for alias_token in normalized_aliases:
                if not alias_token:
                    continue
                score = -1
                if header_token == alias_token:
                    score = 300
                elif header_token.endswith(alias_token):
                    score = 200 + len(alias_token)
                elif alias_token in header_token:
                    score = 100 + len(alias_token)
                if score > best_score:
                    best_score = score
                    best_col = col

        if best_col is not None:
            found[key] = best_col

    missing = [key for key in alias_map if key not in found]
    if missing:
        raise ValueError(f"Sheet {ws.title} thieu header: {', '.join(missing)}")
    return found
