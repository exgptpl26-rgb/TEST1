"""Central env file paths and loaders."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv

CONFIG_DIR = Path("config")
DATABASE_ENV_PATH = CONFIG_DIR / "database.env"
PORTAL_ENV_PATH = CONFIG_DIR / "portal.env"
SQLITE_ENV_PATH = CONFIG_DIR / "sqlite.env"
PRIVATE_SECRETS_ENV_PATH = CONFIG_DIR / "private.secrets.env"


def load_private_secrets_env() -> None:
    if PRIVATE_SECRETS_ENV_PATH.exists():
        load_dotenv(PRIVATE_SECRETS_ENV_PATH, override=True)


def load_database_env() -> None:
    load_dotenv(DATABASE_ENV_PATH)
    load_private_secrets_env()


def load_portal_env() -> None:
    load_dotenv(PORTAL_ENV_PATH)
    load_private_secrets_env()


def load_sqlite_env() -> None:
    load_dotenv(SQLITE_ENV_PATH)
    load_private_secrets_env()
