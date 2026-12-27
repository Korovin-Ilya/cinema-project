"""Общие функции резервного копирования и восстановления SQLite.

Используются командами db_backup, db_restore и db_simulate_failure.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import CommandError

DOMAIN_TABLES = (
    "auth_user",
    "planner_genre",
    "planner_tag",
    "planner_moviestatus",
    "planner_sessionstatus",
    "planner_bookingstatus",
    "planner_movie",
    "planner_movie_tags",
    "planner_review",
    "planner_cinema",
    "planner_hall",
    "planner_cinemasession",
    "planner_booking",
    "planner_customerprofile",
    "planner_ticket",
    "audit_log",
)


def database_path() -> Path:
    config = settings.DATABASES["default"]
    if config["ENGINE"] != "django.db.backends.sqlite3":
        raise CommandError(
            "Команда поддерживает только SQLite. "
            "Для PostgreSQL используйте pg_dump и pg_restore."
        )
    path = Path(config["NAME"])
    if not path.is_absolute():
        path = Path(settings.BASE_DIR) / path
    return path


def display_path(path: Path) -> str:
    for base in (Path.cwd(), Path(settings.BASE_DIR)):
        try:
            return str(path.relative_to(base))
        except ValueError:
            continue
    return str(path)


def human_size(size: int) -> str:
    return f"{size:,}".replace(",", " ") + " байт"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def integrity(path: Path) -> tuple[bool, str]:
    connection = sqlite3.connect(path)
    try:
        row = connection.execute("PRAGMA integrity_check").fetchone()
    finally:
        connection.close()
    message = row[0] if row else "нет ответа"
    return message == "ok", message


def foreign_key_issues(path: Path) -> list[tuple]:
    connection = sqlite3.connect(path)
    try:
        return list(connection.execute("PRAGMA foreign_key_check"))
    finally:
        connection.close()


def table_counts(path: Path) -> list[tuple[str, int | None]]:
    connection = sqlite3.connect(path)
    try:
        existing = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        result: list[tuple[str, int | None]] = []
        for table in DOMAIN_TABLES:
            if table not in existing:
                result.append((table, None))
                continue
            count = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]
            result.append((table, count))
        return result
    finally:
        connection.close()


def copy_database(source: Path, target: Path) -> None:
    source_connection = sqlite3.connect(source)
    target_connection = sqlite3.connect(target)
    try:
        source_connection.backup(target_connection)
    finally:
        target_connection.close()
        source_connection.close()
