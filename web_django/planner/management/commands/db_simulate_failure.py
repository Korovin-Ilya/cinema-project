"""Имитация сбоя: удаление таблицы из базы данных SQLite."""
from __future__ import annotations

import sqlite3

from django.core.management.base import BaseCommand, CommandError

from planner.db_backup_utils import database_path, display_path


class Command(BaseCommand):
    help = "Имитирует сбой: удаляет указанную таблицу из базы данных"

    def add_arguments(self, parser):
        parser.add_argument(
            "--table",
            required=True,
            help="Имя таблицы, которую нужно удалить",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Подтверждение удаления таблицы",
        )

    def handle(self, *args, **options):
        db_path = database_path()
        table = options["table"]

        connection = sqlite3.connect(db_path)
        try:
            exists = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (table,),
            ).fetchone()
            if not exists:
                raise CommandError(f"Таблица {table} не найдена.")
            rows = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]
            if not options["yes"]:
                raise CommandError(
                    f"Будет удалена таблица {table}, строк: {rows}. "
                    "Повторите команду с ключом --yes."
                )

            self.stdout.write("=" * 78)
            self.stdout.write(" ИМИТАЦИЯ СБОЯ: УДАЛЕНИЕ ТАБЛИЦЫ")
            self.stdout.write("=" * 78)
            self.stdout.write(f"База: {display_path(db_path)}")
            self.stdout.write(f"Таблица: {table}")
            self.stdout.write(f"Строк до сбоя: {rows}")
            self.stdout.write("-" * 78)

            connection.execute(f'DROP TABLE "{table}"')
            connection.commit()
        finally:
            connection.close()

        self.stdout.write(f"Таблица {table} удалена.")
        self.stdout.write(f"Потеряно строк: {rows}.")
        self.stdout.write("Часть данных недоступна, требуется восстановление.")
