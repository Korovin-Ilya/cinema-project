"""Создание полной резервной копии базы данных SQLite."""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand

from planner.db_backup_utils import (
    copy_database,
    database_path,
    display_path,
    human_size,
    integrity,
    sha256,
    table_counts,
)


class Command(BaseCommand):
    help = "Создаёт полную резервную копию базы данных SQLite"

    def add_arguments(self, parser):
        parser.add_argument(
            "--output-dir",
            default="backups",
            help="Папка для резервных копий, по умолчанию backups",
        )
        parser.add_argument(
            "--label",
            default="full",
            help="Метка копии в имени файла, по умолчанию full",
        )

    def handle(self, *args, **options):
        db_path = database_path()
        output_dir = Path(options["output_dir"])
        if not output_dir.is_absolute():
            output_dir = db_path.parent / output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        target = output_dir / f"cinema_{options['label']}_{stamp}.sqlite3"
        copy_database(db_path, target)

        ok, message = integrity(target)
        counts = table_counts(target)
        rows = sum(count for _, count in counts if count is not None)
        tables = len([count for _, count in counts if count is not None])

        self.stdout.write("=" * 78)
        self.stdout.write(" РЕЗЕРВНОЕ КОПИРОВАНИЕ БАЗЫ ДАННЫХ «КИНОТЕАТР»")
        self.stdout.write("=" * 78)
        self.stdout.write(f"СУБД: SQLite {sqlite3.sqlite_version}")
        self.stdout.write(f"База: {display_path(db_path)}")
        self.stdout.write("-" * 78)
        self.stdout.write(f"Копия: {display_path(target)}")
        self.stdout.write(f"Размер: {human_size(target.stat().st_size)}")
        self.stdout.write(f"Таблиц: {tables}")
        self.stdout.write(f"Строк: {rows}")
        self.stdout.write(f"Целостность копии: {message}")
        self.stdout.write(f"SHA-256: {sha256(target)}")
        self.stdout.write("-" * 78)

        if not ok:
            self.stderr.write("Копия повреждена, использовать её нельзя.")
            return
        self.stdout.write("Резервная копия создана успешно.")
