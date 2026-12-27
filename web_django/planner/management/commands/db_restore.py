"""Восстановление базы данных SQLite из резервной копии."""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connections

from planner.db_backup_utils import (
    copy_database,
    database_path,
    display_path,
    foreign_key_issues,
    human_size,
    integrity,
    table_counts,
)

REQUIRED_TABLES = ("auth_user", "planner_movie", "planner_booking", "planner_ticket")


class Command(BaseCommand):
    help = "Восстанавливает базу данных SQLite из резервной копии"

    def add_arguments(self, parser):
        parser.add_argument("backup", help="Путь к файлу резервной копии")
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Подтверждение замены текущей базы данных",
        )
        parser.add_argument(
            "--no-safety-copy",
            action="store_true",
            help="Не создавать страховочную копию текущего состояния",
        )

    def handle(self, *args, **options):
        db_path = database_path()
        source = Path(options["backup"])
        if not source.is_absolute() and not source.exists():
            alternative = db_path.parent / source
            if alternative.exists():
                source = alternative

        if not source.is_file():
            raise CommandError(f"Файл резервной копии не найден: {options['backup']}")

        ok, message = integrity(source)
        if not ok:
            raise CommandError(f"Резервная копия повреждена: {message}")

        connection = sqlite3.connect(source)
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        finally:
            connection.close()

        missing = [table for table in REQUIRED_TABLES if table not in tables]
        if missing:
            raise CommandError(
                "В резервной копии отсутствуют таблицы: " + ", ".join(missing)
            )
        if not options["yes"]:
            raise CommandError(
                "Текущая база будет заменена. Повторите команду с ключом --yes."
            )

        safety_copy = None
        if not options["no_safety_copy"]:
            backup_dir = db_path.parent / "backups"
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
            safety_copy = backup_dir / f"cinema_before_restore_{stamp}.sqlite3"
            copy_database(db_path, safety_copy)

        connections.close_all()
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(db_path) + suffix)
            if sidecar.exists():
                sidecar.unlink()
        shutil.copy2(source, db_path)

        ok, message = integrity(db_path)
        issues = foreign_key_issues(db_path)
        counts = table_counts(db_path)
        rows = sum(count for _, count in counts if count is not None)
        present = [count for _, count in counts if count is not None]

        self.stdout.write("=" * 78)
        self.stdout.write(" ВОССТАНОВЛЕНИЕ БАЗЫ ДАННЫХ ИЗ РЕЗЕРВНОЙ КОПИИ")
        self.stdout.write("=" * 78)
        self.stdout.write(f"База: {display_path(db_path)}")
        self.stdout.write(f"Источник: {display_path(source)}")
        self.stdout.write(f"Размер копии: {human_size(source.stat().st_size)}")
        if safety_copy is not None:
            self.stdout.write(f"Страховочная копия: {display_path(safety_copy)}")
        self.stdout.write(f"Целостность после восстановления: {message}")
        if issues:
            self.stdout.write(f"Нарушения внешних ключей: {len(issues)}")
            for issue in issues:
                self.stdout.write(f"  {issue}")
        else:
            self.stdout.write("Нарушения внешних ключей: не обнаружены")
        self.stdout.write(
            f"Таблиц: {len(present)}, строк: {rows}"
        )
        self.stdout.write("-" * 78)
        for table, count in counts:
            if count is None:
                self.stdout.write(f"  {table:28s} ОТСУТСТВУЕТ")
            else:
                self.stdout.write(f"  {table:28s} {count:>6}")
        self.stdout.write("-" * 78)
        if not ok or issues:
            self.stderr.write("Восстановление завершено с замечаниями.")
            return
        self.stdout.write("База данных восстановлена успешно.")
