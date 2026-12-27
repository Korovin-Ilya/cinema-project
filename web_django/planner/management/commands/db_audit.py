"""Аудит базы данных проекта «Кинотеатр».

Команда печатает отчёт, который используется при администрировании БД:
версия СУБД, количество строк, внешние ключи с правилами ON DELETE/UPDATE,
CHECK/UNIQUE-ограничения, проверка осиротевших строк и роли СУБД.

Запуск:
    python manage.py db_audit
    python manage.py db_audit --tables
"""
from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import connection

ACTION_NAMES = {
    "a": "NO ACTION",
    "r": "RESTRICT",
    "c": "CASCADE",
    "n": "SET NULL",
    "d": "SET DEFAULT",
}
AUDIT_TABLES = (
    "auth_user",
    "planner_genre",
    "planner_tag",
    "planner_movie",
    "planner_movie_tags",
    "planner_review",
    "planner_cinema",
    "planner_hall",
    "planner_cinemasession",
    "planner_booking",
    "planner_ticket",
    "planner_customerprofile",
)


class Command(BaseCommand):
    help = "Показывает состояние ограничений, связей и ролей БД"

    def add_arguments(self, parser):
        parser.add_argument(
            "--tables",
            action="store_true",
            help="Показать количество строк по таблицам",
        )

    def handle(self, *args, **options):
        vendor = connection.vendor
        self.stdout.write("=" * 78)
        self.stdout.write(" АУДИТ БАЗЫ ДАННЫХ «КИНОТЕАТР»")
        self.stdout.write("=" * 78)
        self.stdout.write(f"СУБД: {self._server_version(vendor)}")
        self.stdout.write(f"База: {connection.settings_dict.get('NAME')}")
        self.stdout.write("")

        with connection.cursor() as cursor:
            tables = [
                table
                for table in connection.introspection.table_names(cursor)
                if table in AUDIT_TABLES
            ]
            if options["tables"]:
                self._print_counts(cursor, tables)
            self._print_foreign_keys(cursor, vendor, tables)
            self._print_constraints(cursor, vendor, tables)
            self._print_orphans(cursor, vendor, tables)
            self._print_roles(cursor, vendor)

    # ------------------------------------------------------------------ info
    def _server_version(self, vendor: str) -> str:
        with connection.cursor() as cursor:
            if vendor == "postgresql":
                cursor.execute("SHOW server_version")
                return f"PostgreSQL {cursor.fetchone()[0]}"
            if vendor == "sqlite":
                cursor.execute("SELECT sqlite_version()")
                return f"SQLite {cursor.fetchone()[0]}"
        return vendor

    def _q(self, name: str) -> str:
        return connection.ops.quote_name(name)

    def _print_counts(self, cursor, tables):
        self.stdout.write("--- Количество строк -------------------------------------------")
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {self._q(table)}")
            self.stdout.write(f"  {table:28s} {cursor.fetchone()[0]:>6}")
        self.stdout.write("")

    # -------------------------------------------------------------------- fk
    def _print_foreign_keys(self, cursor, vendor, tables):
        self.stdout.write("--- Внешние ключи и правила ------------------------------------")
        if vendor == "postgresql":
            cursor.execute(
                """
                SELECT conrelid::regclass::text, conname, confrelid::regclass::text,
                       confdeltype, confupdtype
                FROM pg_constraint
                WHERE contype = 'f' AND connamespace = 'public'::regnamespace
                  AND conrelid::regclass::text = ANY(%s)
                ORDER BY 1, 2
                """,
                [list(AUDIT_TABLES)],
            )
            for table, name, target, on_delete, on_update in cursor.fetchall():
                self.stdout.write(
                    f"  {table:24s} -> {target:24s} "
                    f"ON DELETE {ACTION_NAMES.get(on_delete, on_delete):9s} "
                    f"ON UPDATE {ACTION_NAMES.get(on_update, on_update)}"
                )
        elif vendor == "sqlite":
            for table in tables:
                cursor.execute(f"PRAGMA foreign_key_list({self._q(table)})")
                for row in cursor.fetchall():
                    target, source_col = row[2], row[3]
                    on_update, on_delete = row[5], row[6]
                    self.stdout.write(
                        f"  {table:24s} -> {target:24s} "
                        f"ON DELETE {on_delete:9s} ON UPDATE {on_update}"
                    )
        self.stdout.write("")

    # ------------------------------------------------------------ constraints
    def _print_constraints(self, cursor, vendor, tables):
        self.stdout.write("--- CHECK- и UNIQUE-ограничения --------------------------------")
        if vendor == "postgresql":
            cursor.execute(
                """
                SELECT conrelid::regclass::text, conname, pg_get_constraintdef(oid)
                FROM pg_constraint
                WHERE connamespace = 'public'::regnamespace
                  AND contype IN ('c', 'u')
                  AND conrelid::regclass::text = ANY(%s)
                ORDER BY 1, 2
                """,
                [list(AUDIT_TABLES)],
            )
            for table, name, definition in cursor.fetchall():
                self.stdout.write(f"  {table:24s} {name:42s} {definition}")
        elif vendor == "sqlite":
            for table in tables:
                constraints = connection.introspection.get_constraints(cursor, table)
                for name, info in sorted(constraints.items()):
                    is_check = bool(info.get("check"))
                    is_unique = bool(info.get("unique")) and not info.get(
                        "primary_key"
                    ) and not info.get("foreign_key")
                    if not (is_check or is_unique):
                        continue
                    kind = "CHECK" if is_check else "UNIQUE"
                    columns = ", ".join(info.get("columns") or [])
                    if columns:
                        self.stdout.write(
                            f"  {table:24s} {name:32s} {kind} ({columns})"
                        )
                    else:
                        self.stdout.write(
                            f"  {table:24s} {name:32s} {kind}"
                        )
        self.stdout.write("")

    # --------------------------------------------------------------- orphans
    def _print_orphans(self, cursor, vendor, tables):
        self.stdout.write("--- Проверка ссылочной целостности -----------------------------")
        if vendor == "sqlite":
            cursor.execute("PRAGMA foreign_key_check")
            broken = cursor.fetchall()
        elif vendor == "postgresql":
            cursor.execute(
                """
                SELECT conrelid::regclass::text, conname,
                       a.attname, confrelid::regclass::text, ta.attname
                FROM pg_constraint c
                JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
                JOIN pg_attribute ta ON ta.attrelid = c.confrelid AND ta.attnum = ANY (c.confkey)
                WHERE c.contype = 'f' AND c.connamespace = 'public'::regnamespace
                """
            )
            broken = []
            for table, name, column, target, target_column in cursor.fetchall():
                cursor.execute(
                    f"SELECT COUNT(*) FROM {self._q(table)} s "
                    f"LEFT JOIN {self._q(target)} t ON s.{self._q(column)} = t.{self._q(target_column)} "
                    f"WHERE s.{self._q(column)} IS NOT NULL AND t.{self._q(target_column)} IS NULL"
                )
                count = cursor.fetchone()[0]
                if count:
                    broken.append((table, name, column, count))
        else:
            broken = []
        if broken:
            for item in broken:
                self.stdout.write(f"  НАРУШЕНИЕ: {item}")
        else:
            self.stdout.write("  Нарушений не найдено (0 осиротевших строк).")
        self.stdout.write("")

    # ----------------------------------------------------------------- roles
    def _print_roles(self, cursor, vendor):
        self.stdout.write("--- Учётные записи и роли СУБД ---------------------------------")
        if vendor == "postgresql":
            cursor.execute(
                """
                SELECT rolname, rolsuper, rolcanlogin, rolcreatedb, rolcreaterole
                FROM pg_roles
                WHERE rolname LIKE 'cinema_%'
                ORDER BY rolname
                """
            )
            for role, superuser, login, createdb, createrole in cursor.fetchall():
                self.stdout.write(
                    f"  {role:18s} login={login!s:5s} super={superuser!s:5s} "
                    f"createdb={createdb!s:5s} createrole={createrole}"
                )
        else:
            self.stdout.write(
                "  SQLite не поддерживает роли СУБД: разграничение доступа "
                "выполняется средствами Django (пользователи, группы, permissions)."
            )
        self.stdout.write("=" * 78)
