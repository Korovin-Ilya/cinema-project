"""Триггеры согласованности сеанса билета и бронирования.

Поле ticket.session_id оставлено намеренно: оно входит в уникальное
ограничение на место и ускоряет выборку билетов по сеансу. Триггеры
не позволяют сохранить билет с сеансом, отличным от сеанса брони.
"""
from django.db import migrations

TRIGGERS = (
    """
    CREATE TRIGGER IF NOT EXISTS trg_ticket_booking_session_guard
    BEFORE INSERT ON planner_ticket
    FOR EACH ROW
    WHEN NEW.session_id != (
        SELECT session_id FROM planner_booking WHERE id = NEW.booking_id
    )
    BEGIN
        SELECT RAISE(ABORT, 'Сеанс билета не совпадает с сеансом бронирования');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_ticket_booking_session_update_guard
    BEFORE UPDATE OF booking_id, session_id ON planner_ticket
    FOR EACH ROW
    WHEN NEW.session_id != (
        SELECT session_id FROM planner_booking WHERE id = NEW.booking_id
    )
    BEGIN
        SELECT RAISE(ABORT, 'Сеанс билета не совпадает с сеансом бронирования');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_booking_session_guard
    BEFORE UPDATE OF session_id ON planner_booking
    FOR EACH ROW
    WHEN EXISTS (
        SELECT 1 FROM planner_ticket
        WHERE booking_id = OLD.id AND session_id != NEW.session_id
    )
    BEGIN
        SELECT RAISE(ABORT, 'Нельзя сменить сеанс брони с проданными билетами');
    END
    """,
)

DROP = (
    "DROP TRIGGER IF EXISTS trg_booking_session_guard",
    "DROP TRIGGER IF EXISTS trg_ticket_booking_session_update_guard",
    "DROP TRIGGER IF EXISTS trg_ticket_booking_session_guard",
)


def _execute(statements, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


def forwards(apps, schema_editor):
    _execute(TRIGGERS, schema_editor)


def backwards(apps, schema_editor):
    _execute(DROP, schema_editor)


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0007_normalization_statuses_indexes"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
