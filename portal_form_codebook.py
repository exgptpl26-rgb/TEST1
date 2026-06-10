"""Portal form codebook loader and resolver.

This helper lets user-facing tooling resolve short codes such as:
- ADD_VIO
- VIO01
- VIO_START_DATE
- VIO_SAVE

The codebook can also carry memory/info hints:
- portal_text_exact
- user_hint_vi
- when_to_use
- memory_tag
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_CODEBOOK_PATH = Path("config/portal/portal_form_codebook.json")
FALLBACK_TEMPLATE_PATH = Path("config/portal/portal_form_codebook.template.json")


def clean_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def normalize_code(value: Any) -> str:
    text = clean_text(value).upper()
    for old, new in {
        " ": "_",
        "-": "_",
        "/": "_",
        "\\": "_",
        ".": "_",
    }.items():
        text = text.replace(old, new)
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_")


def load_portal_form_codebook(path: Path | None = None) -> dict[str, Any]:
    source = path or DEFAULT_CODEBOOK_PATH
    if not source.exists():
        source = FALLBACK_TEMPLATE_PATH
    return json.loads(source.read_text(encoding="utf-8"))


def glossary_map(codebook: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    book = codebook or load_portal_form_codebook()
    glossary = book.get("glossary")
    if not isinstance(glossary, dict):
        return {}
    return {
        normalize_code(key): value for key, value in glossary.items() if isinstance(value, dict)
    }


def _action_map(codebook: dict[str, Any]) -> dict[str, dict[str, Any]]:
    actions = codebook.get("actions")
    if not isinstance(actions, dict):
        return {}
    return {normalize_code(key): value for key, value in actions.items() if isinstance(value, dict)}


def resolve_action(
    action_token: Any, codebook: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    book = codebook or load_portal_form_codebook()
    actions = _action_map(book)
    token = normalize_code(action_token)
    if token in actions:
        return actions[token]
    for action_key, action_payload in actions.items():
        short_codes = action_payload.get("user_short_codes")
        if isinstance(short_codes, list) and token in {
            normalize_code(item) for item in short_codes
        }:
            return {"action_code": action_key, **action_payload}
    return None


def resolve_variant(
    action_token: Any,
    variant_token: Any,
    codebook: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    action_payload = resolve_action(action_token, codebook=codebook)
    if not action_payload:
        return None
    token = normalize_code(variant_token)
    variants = action_payload.get("variants")
    if not isinstance(variants, list):
        return None
    for variant in variants:
        if not isinstance(variant, dict):
            continue
        variant_code = normalize_code(variant.get("variant_code"))
        short_codes = variant.get("user_short_codes")
        short_code_set = (
            {normalize_code(item) for item in short_codes}
            if isinstance(short_codes, list)
            else set()
        )
        if token == variant_code or token in short_code_set:
            return variant
    return None


def resolve_field(
    action_token: Any,
    field_token: Any,
    codebook: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    action_payload = resolve_action(action_token, codebook=codebook)
    if not action_payload:
        return None
    token = normalize_code(field_token)
    fields = action_payload.get("fields")
    if not isinstance(fields, list):
        return None
    for field in fields:
        if not isinstance(field, dict):
            continue
        short_codes = field.get("user_short_codes")
        short_code_set = (
            {normalize_code(item) for item in short_codes}
            if isinstance(short_codes, list)
            else set()
        )
        region_code = normalize_code(field.get("region_code"))
        if (
            token == normalize_code(field.get("field_code"))
            or token == region_code
            or token in short_code_set
        ):
            return field
    return None


def resolve_region(
    action_token: Any,
    region_token: Any,
    codebook: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    return resolve_field(action_token, region_token, codebook=codebook)


def resolve_button(
    action_token: Any,
    button_token: Any,
    codebook: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    action_payload = resolve_action(action_token, codebook=codebook)
    if not action_payload:
        return None
    token = normalize_code(button_token)
    buttons = action_payload.get("buttons")
    if not isinstance(buttons, list):
        return None
    for button in buttons:
        if not isinstance(button, dict):
            continue
        if token == normalize_code(button.get("button_code")):
            return button
    return None


def build_info_card(payload: dict[str, Any] | None) -> dict[str, str]:
    item = payload or {}
    return {
        "label_vi": clean_text(item.get("label_vi")),
        "label_en": clean_text(item.get("label_en")),
        "portal_text_exact": clean_text(item.get("portal_text_exact")),
        "user_hint_vi": clean_text(item.get("user_hint_vi")),
        "when_to_use": clean_text(item.get("when_to_use")),
        "memory_tag": clean_text(item.get("memory_tag")),
        "info_note_vi": clean_text(item.get("info_note_vi")),
    }


def codebook_help(
    code_token: Any,
    action_token: Any | None = None,
    codebook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    book = codebook or load_portal_form_codebook()
    token = normalize_code(code_token)

    glossary = glossary_map(book)
    if token in glossary:
        return {
            "kind": "glossary",
            "code": token,
            **build_info_card(glossary[token]),
            **glossary[token],
        }

    if action_token:
        variant_payload = resolve_variant(action_token, token, codebook=book)
        if variant_payload:
            return {
                "kind": "variant",
                "action_code": normalize_code(action_token),
                "code": normalize_code(variant_payload.get("variant_code")),
                **build_info_card(variant_payload),
                **variant_payload,
            }
        field_payload = resolve_field(action_token, token, codebook=book)
        if field_payload:
            return {
                "kind": "field_or_region",
                "action_code": normalize_code(action_token),
                "code": normalize_code(field_payload.get("field_code")),
                "region_code": normalize_code(field_payload.get("region_code")),
                **build_info_card(field_payload),
                **field_payload,
            }
        button_payload = resolve_button(action_token, token, codebook=book)
        if button_payload:
            return {
                "kind": "button",
                "action_code": normalize_code(action_token),
                "code": normalize_code(button_payload.get("button_code")),
                **build_info_card(button_payload),
                **button_payload,
            }

    action_payload = resolve_action(token, codebook=book)
    if action_payload:
        action_code = normalize_code(action_payload.get("action_code") or token)
        return {
            "kind": "action",
            "action_code": action_code,
            "code": action_code,
            **build_info_card(action_payload),
            **action_payload,
        }

    return {
        "kind": "unknown",
        "code": token,
        "user_hint_vi": "Khong tim thay ma trong codebook hien tai.",
    }
