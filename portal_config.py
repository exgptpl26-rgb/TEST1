"""Portal runtime configuration loader.

Keeps portal credentials and browser settings separate from config/database.env.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from config.env_paths import load_portal_env
from config.output_settings import resolve_debug_profile_dir


@dataclass(frozen=True)
class PortalConfig:
    browser_kind: str
    portal_url: str
    portal_username: str
    portal_password: str
    browser_path: str
    profile_dir: Path
    headless: bool
    auto_login_timeout_seconds: float
    semi_auto_timeout_seconds: float
    manual_timeout_seconds: float
    post_login_hold_seconds: float
    keep_open: bool


def _truthy(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def load_portal_config() -> PortalConfig:
    load_portal_env()
    browser_kind = (os.getenv("PORTAL_BROWSER_KIND") or "chromium").strip().lower()
    portal_url = (os.getenv("PORTAL_URL") or "about:blank").strip()
    portal_username = (os.getenv("PORTAL_USERNAME") or "").strip()
    portal_password = (os.getenv("PORTAL_PASSWORD") or "").strip()
    browser_path = (os.getenv("PORTAL_BROWSER_PATH") or "").strip()
    default_profile = (
        "runtime/portal_chromium_profile"
        if browser_kind == "chromium"
        else "runtime/portal_edge_profile"
    )
    configured_profile_dir = resolve_debug_profile_dir()
    profile_dir = Path(os.getenv("PORTAL_PROFILE_DIR") or configured_profile_dir or default_profile).resolve()
    headless = _truthy(os.getenv("PORTAL_HEADLESS"), default=False)
    auto_login_timeout_seconds = max(
        3.0, float((os.getenv("PORTAL_AUTO_LOGIN_TIMEOUT_SECONDS") or "15").strip())
    )
    semi_auto_timeout_seconds = max(
        5.0, float((os.getenv("PORTAL_SEMI_AUTO_TIMEOUT_SECONDS") or "60").strip())
    )
    manual_timeout_seconds = max(
        30.0, float((os.getenv("PORTAL_MANUAL_TIMEOUT_SECONDS") or "300").strip())
    )
    post_login_hold_seconds = max(
        0.0, float((os.getenv("PORTAL_POST_LOGIN_HOLD_SECONDS") or "20").strip())
    )
    keep_open = _truthy(os.getenv("PORTAL_KEEP_OPEN"), default=False)

    return PortalConfig(
        browser_kind=browser_kind,
        portal_url=portal_url,
        portal_username=portal_username,
        portal_password=portal_password,
        browser_path=browser_path,
        profile_dir=profile_dir,
        headless=headless,
        auto_login_timeout_seconds=auto_login_timeout_seconds,
        semi_auto_timeout_seconds=semi_auto_timeout_seconds,
        manual_timeout_seconds=manual_timeout_seconds,
        post_login_hold_seconds=post_login_hold_seconds,
        keep_open=keep_open,
    )
