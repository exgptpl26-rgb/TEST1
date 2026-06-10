"""Supabase/Postgres connectivity check with practical diagnostics."""

from __future__ import annotations

import os
import socket
import sys
from dataclasses import dataclass
from urllib.parse import urlsplit

from config.env_paths import DATABASE_ENV_PATH, load_database_env

try:
    import psycopg2
except ModuleNotFoundError:
    print("[LOI] Chua cai psycopg2. Hay chay setup.bat truoc.")
    raise SystemExit(2)


PLACEHOLDER_TOKENS = ("your_password_here", "db.xxxxx", "[your-password]", "<password>")


@dataclass(frozen=True)
class Candidate:
    label: str
    args: tuple[object, ...]
    kwargs: dict[str, object]


def normalize_text(value: str | None) -> str:
    return (value or "").strip()


def looks_like_placeholder(value: str) -> bool:
    lowered = value.lower()
    return any(token in lowered for token in PLACEHOLDER_TOKENS)


def build_candidates() -> list[Candidate]:
    load_database_env()
    candidates: list[Candidate] = []

    db_url = normalize_text(os.getenv("DB_URL"))
    if db_url and not looks_like_placeholder(db_url):
        candidates.append(Candidate(label="DB_URL", args=(db_url,), kwargs={}))

    host = normalize_text(os.getenv("DB_HOST"))
    port = normalize_text(os.getenv("DB_PORT")) or "5432"
    db_name = normalize_text(os.getenv("DB_NAME")) or "postgres"
    user = normalize_text(os.getenv("DB_USER")) or "postgres"
    password = normalize_text(os.getenv("DB_PASSWORD"))

    if host and password and not looks_like_placeholder(password):
        candidates.append(
            Candidate(
                label="DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD",
                args=(),
                kwargs={
                    "host": host,
                    "port": int(port),
                    "dbname": db_name,
                    "user": user,
                    "password": password,
                },
            )
        )

    return candidates


def extract_host(db_url: str) -> str:
    try:
        return urlsplit(db_url).hostname or ""
    except Exception:
        return ""


def diagnose_dns(host: str) -> tuple[bool, bool, int, int, str]:
    try:
        infos = socket.getaddrinfo(host, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except OSError as exc:
        return (False, False, 0, 0, str(exc))

    ipv4_count = sum(1 for info in infos if info[0] == socket.AF_INET)
    ipv6_count = sum(1 for info in infos if info[0] == socket.AF_INET6)
    return (True, ipv4_count > 0, ipv4_count, ipv6_count, "")


def print_uri_hints(db_url: str) -> None:
    try:
        parsed = urlsplit(db_url)
    except Exception:
        parsed = None

    if "[" in db_url or "]" in db_url:
        print("[GOI Y] Khong dung [] quanh password trong DB_URL.")

    if parsed and parsed.netloc.count("@") > 1:
        print("[GOI Y] Password co ky tu '@' can encode thanh '%40' trong DB_URL.")


def print_dns_hints(db_url: str) -> None:
    host = extract_host(db_url)
    if not host:
        return

    is_direct_supabase_host = host.endswith(".supabase.co") and ".pooler." not in host
    ok, has_ipv4, ipv4_count, ipv6_count, error = diagnose_dns(host)
    if not ok:
        print(f"[DNS] Khong phan tich duoc host {host}: {error}")
        if is_direct_supabase_host:
            print(
                "[GOI Y] Ban dang dung host direct Supabase. Hay doi sang 'Session pooler' (IPv4)."
            )
            print("[GOI Y] Vao Supabase > Connect > copy Session pooler URI va thay DB_URL.")
        return

    print(f"[DNS] host={host} ipv4={ipv4_count} ipv6={ipv6_count}")
    if ipv6_count > 0 and not has_ipv4:
        print("[GOI Y] Host direct chi co IPv6. Mang hien tai co the khong ho tro IPv6.")
        print("[GOI Y] Vao Supabase > Connect > copy 'Session pooler' (IPv4) va thay vao DB_URL.")
        print("[GOI Y] Session pooler format thuong la:")
        print(
            "        postgresql://postgres.<project_ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres"
        )


def try_connect(candidate: Candidate) -> tuple[bool, str]:
    kwargs = dict(candidate.kwargs)
    kwargs.setdefault("connect_timeout", 10)
    try:
        conn = psycopg2.connect(*candidate.args, **kwargs)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM companies")
        count = int(cur.fetchone()[0])
        conn.close()
        return (True, f"[OK] Ket noi thanh cong qua {candidate.label}. companies={count}")
    except Exception as exc:  # noqa: BLE001 - keep raw message for operator debugging
        return (False, str(exc))


def main() -> int:
    candidates = build_candidates()
    if not candidates:
        print("[LOI] Chua co ket noi hop le.")
        print(
            f"[GOI Y] Cap nhat {DATABASE_ENV_PATH} voi DB_URL hoac bo DB_HOST/DB_PORT/DB_NAME/DB_USER/DB_PASSWORD."
        )
        return 1

    errors: list[tuple[Candidate, str]] = []
    for candidate in candidates:
        ok, message = try_connect(candidate)
        if ok:
            print(message)
            return 0
        errors.append((candidate, message))

    first_db_url = normalize_text(os.getenv("DB_URL"))

    print("[LOI] Ket noi that bai qua tat ca cau hinh da co:")
    for candidate, error in errors:
        print(f" - {candidate.label}: {error}")

    if first_db_url:
        print_uri_hints(first_db_url)
        if any("could not translate host name" in error.lower() for _, error in errors):
            print_dns_hints(first_db_url)

    return 1


if __name__ == "__main__":
    sys.exit(main())
