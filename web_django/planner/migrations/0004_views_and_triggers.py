"""Database-side analytics views and integrity triggers.

SQLite is the project database, so the objects are created with SQLite SQL.
On other backends the migration is a no-op: the same business rules are
already enforced by DRF serializers.
"""
from django.db import migrations

VIEWS = (
    """
    CREATE VIEW IF NOT EXISTS v_session_summary AS
    SELECT
        s.id AS session_id,
        m.title AS movie,
        c.name AS cinema,
        h.name AS hall,
        datetime(s.starts_at) AS starts_at,
        s.price AS ticket_price,
        s.status AS session_status,
        h.rows_count * h.seats_per_row AS capacity,
        COUNT(t.id) AS sold_tickets,
        h.rows_count * h.seats_per_row - COUNT(t.id) AS free_seats,
        ROUND(COUNT(t.id) * 100.0 / (h.rows_count * h.seats_per_row), 1) AS occupancy_pct,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue
    FROM planner_cinemasession s
    JOIN planner_movie m ON m.id = s.movie_id
    JOIN planner_hall h ON h.id = s.hall_id
    JOIN planner_cinema c ON c.id = h.cinema_id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY s.id
    """,
    """
    CREATE VIEW IF NOT EXISTS v_cinema_revenue AS
    SELECT
        c.id AS cinema_id,
        c.name AS cinema,
        COUNT(DISTINCT s.id) AS sessions,
        COUNT(t.id) AS tickets,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue,
        ROUND(COALESCE(AVG(t.price), 0), 2) AS avg_ticket_price
    FROM planner_cinema c
    LEFT JOIN planner_hall h ON h.cinema_id = c.id
    LEFT JOIN planner_cinemasession s ON s.hall_id = h.id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY c.id
    """,
    """
    CREATE VIEW IF NOT EXISTS v_movie_stats AS
    SELECT
        m.id AS movie_id,
        m.title,
        m.status,
        COUNT(DISTINCT s.id) AS sessions,
        COUNT(t.id) AS tickets,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue,
        (SELECT COUNT(*) FROM planner_review r WHERE r.movie_id = m.id) AS reviews
    FROM planner_movie m
    LEFT JOIN planner_cinemasession s ON s.movie_id = m.id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY m.id
    """,
)

TRIGGERS = (
    """
    CREATE TRIGGER IF NOT EXISTS trg_ticket_seat_guard
    BEFORE INSERT ON planner_ticket
    FOR EACH ROW
    BEGIN
        SELECT CASE
            WHEN NEW.row < 1 OR NEW.seat_number < 1
                THEN RAISE(ABORT, 'Ряд и место должны быть положительными')
            WHEN NEW.row > (
                    SELECT h.rows_count
                    FROM planner_cinemasession s
                    JOIN planner_hall h ON h.id = s.hall_id
                    WHERE s.id = NEW.session_id)
                OR NEW.seat_number > (
                    SELECT h.seats_per_row
                    FROM planner_cinemasession s
                    JOIN planner_hall h ON h.id = s.hall_id
                    WHERE s.id = NEW.session_id)
                THEN RAISE(ABORT, 'Ряд или место вне размеров зала')
            WHEN EXISTS (
                    SELECT 1 FROM planner_ticket t
                    WHERE t.session_id = NEW.session_id
                      AND t.row = NEW.row
                      AND t.seat_number = NEW.seat_number)
                THEN RAISE(ABORT, 'Место уже продано на этот сеанс')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_ticket_bonus
    AFTER INSERT ON planner_ticket
    FOR EACH ROW
    BEGIN
        UPDATE planner_customerprofile
        SET bonus_points = bonus_points + CAST(NEW.price / 100 AS INTEGER)
        WHERE user_id = (
            SELECT user_id FROM planner_booking WHERE id = NEW.booking_id
        );
    END
    """,
)

DROP = (
    "DROP TRIGGER IF EXISTS trg_ticket_bonus",
    "DROP TRIGGER IF EXISTS trg_ticket_seat_guard",
    "DROP VIEW IF EXISTS v_movie_stats",
    "DROP VIEW IF EXISTS v_cinema_revenue",
    "DROP VIEW IF EXISTS v_session_summary",
)


def _execute(statements, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


def forwards(apps, schema_editor):
    _execute(VIEWS + TRIGGERS, schema_editor)


def backwards(apps, schema_editor):
    _execute(DROP, schema_editor)


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0003_customerprofile"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
