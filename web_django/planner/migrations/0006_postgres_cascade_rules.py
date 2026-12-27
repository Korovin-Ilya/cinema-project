"""Explicit ON DELETE / ON UPDATE rules for PostgreSQL foreign keys.

Django implements ``on_delete`` in Python, so the generated DDL contains the
foreign keys without referential actions.  On SQLite that is acceptable
because the ORM is the only writer, but a real DBMS must protect the data
from direct SQL as well.  This migration rewrites every planner foreign key
on PostgreSQL with the same action that the model declares.

SQLite is left untouched: it cannot ALTER a foreign key, and the project
keeps the ORM-level rules there (the actions below are covered by tests on
PostgreSQL).
"""
from django.conf import settings
from django.db import migrations

# (source table, source column) -> (ON DELETE, ON UPDATE)
FK_ACTIONS = {
    ("planner_hall", "cinema_id"): ("CASCADE", "CASCADE"),
    ("planner_cinemasession", "hall_id"): ("RESTRICT", "CASCADE"),
    ("planner_cinemasession", "movie_id"): ("RESTRICT", "CASCADE"),
    ("planner_review", "movie_id"): ("CASCADE", "CASCADE"),
    ("planner_review", "author_id"): ("RESTRICT", "CASCADE"),
    ("planner_movie", "genre_id"): ("SET NULL", "CASCADE"),
    ("planner_movie", "author_id"): ("RESTRICT", "CASCADE"),
    ("planner_genre", "owner_id"): ("RESTRICT", "CASCADE"),
    ("planner_booking", "user_id"): ("RESTRICT", "CASCADE"),
    ("planner_booking", "session_id"): ("RESTRICT", "CASCADE"),
    ("planner_ticket", "booking_id"): ("CASCADE", "CASCADE"),
    ("planner_ticket", "session_id"): ("RESTRICT", "CASCADE"),
    ("planner_customerprofile", "user_id"): ("CASCADE", "CASCADE"),
    ("planner_movie_tags", "movie_id"): ("CASCADE", "CASCADE"),
    ("planner_movie_tags", "tag_id"): ("CASCADE", "CASCADE"),
}

FK_QUERY = """
    SELECT c.conname,
           c.conrelid::regclass::text AS table_name,
           a.attname AS column_name,
           c.confrelid::regclass::text AS target_name,
           ta.attname AS target_column
    FROM pg_constraint c
    JOIN pg_attribute a
      ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
    JOIN pg_attribute ta
      ON ta.attrelid = c.confrelid AND ta.attnum = ANY (c.confkey)
    WHERE c.contype = 'f'
      AND c.connamespace = 'public'::regnamespace
      AND c.conrelid::regclass::text LIKE 'planner\\_%'
    ORDER BY table_name, column_name
"""


def _fks(cursor):
    cursor.execute(FK_QUERY)
    for name, table, column, target, target_column in cursor.fetchall():
        table = table.replace("public.", "").strip('"')
        target = target.replace("public.", "").strip('"')
        yield name, table, column, target, target_column


def _rewrite(action_map, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    quote = schema_editor.connection.ops.quote_name
    with schema_editor.connection.cursor() as cursor:
        for name, table, column, target, target_column in list(_fks(cursor)):
            cursor.execute(
                "ALTER TABLE %s DROP CONSTRAINT %s"
                % (quote(table), quote(name))
            )
            clauses = ""
            if action_map:
                on_delete, on_update = action_map.get(
                    (table, column), ("NO ACTION", "NO ACTION")
                )
                clauses = " ON DELETE %s ON UPDATE %s" % (on_delete, on_update)
            cursor.execute(
                "ALTER TABLE %s ADD CONSTRAINT %s FOREIGN KEY (%s) "
                "REFERENCES %s (%s)%s DEFERRABLE INITIALLY DEFERRED"
                % (
                    quote(table),
                    quote(name),
                    quote(column),
                    quote(target),
                    quote(target_column),
                    clauses,
                )
            )


def forwards(apps, schema_editor):
    _rewrite(FK_ACTIONS, schema_editor)


def backwards(apps, schema_editor):
    # Restore Django's default (no explicit action).
    _rewrite({}, schema_editor)


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0005_alter_genre_options_alter_movie_options_and_more"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
