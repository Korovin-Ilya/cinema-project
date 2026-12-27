"""Представления сводных отчётов и журнал продаж билетов.

Создаются представления view_movie_stats и view_session_schedule,
таблица audit_log и триггер trg_ticket_sale_audit, который фиксирует
каждую продажу билета. Для SQLite и PostgreSQL используются отдельные
ветки SQL, поскольку синтаксис триггеров различается.
"""
from django.db import migrations, models

SQLITE_OBJECTS = (
    """
    DROP VIEW IF EXISTS view_session_schedule
    """,
    """
    DROP VIEW IF EXISTS view_movie_stats
    """,
    """
    CREATE VIEW view_movie_stats AS
    SELECT
        m.id AS movie_id,
        m.title AS movie_title,
        COUNT(t.id) AS tickets_count,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue
    FROM planner_movie m
    LEFT JOIN planner_cinemasession s ON s.movie_id = m.id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY m.id, m.title
    """,
    """
    CREATE VIEW view_session_schedule AS
    SELECT
        s.id AS session_id,
        s.starts_at AS starts_at,
        m.title AS movie_title,
        c.name AS cinema_name,
        h.name AS hall_name,
        s.price AS price,
        ss.name AS status_name,
        h.rows_count * h.seats_per_row AS capacity,
        COUNT(t.id) AS sold_tickets
    FROM planner_cinemasession s
    JOIN planner_movie m ON m.id = s.movie_id
    JOIN planner_hall h ON h.id = s.hall_id
    JOIN planner_cinema c ON c.id = h.cinema_id
    JOIN planner_sessionstatus ss ON ss.code = s.status
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY
        s.id, s.starts_at, m.title, c.name, h.name,
        s.price, ss.name, h.rows_count, h.seats_per_row
    ORDER BY s.starts_at
    """,
    """
    DROP TRIGGER IF EXISTS trg_ticket_sale_audit
    """,
    """
    CREATE TRIGGER trg_ticket_sale_audit
    AFTER INSERT ON planner_ticket
    FOR EACH ROW
    BEGIN
        INSERT INTO audit_log (
            event_type, entity, entity_id, movie_title, session_starts_at,
            seat_label, amount, message, created_at
        )
        SELECT
            'ticket_sale',
            'planner_ticket',
            NEW.id,
            m.title,
            s.starts_at,
            'ряд ' || NEW.row || ', место ' || NEW.seat_number,
            NEW.price,
            'Продан билет: ' || m.title,
            NEW.created_at
        FROM planner_cinemasession s
        JOIN planner_movie m ON m.id = s.movie_id
        WHERE s.id = NEW.session_id;
    END
    """,
)

POSTGRES_OBJECTS = (
    """
    DROP VIEW IF EXISTS view_session_schedule
    """,
    """
    DROP VIEW IF EXISTS view_movie_stats
    """,
    """
    CREATE VIEW view_movie_stats AS
    SELECT
        m.id AS movie_id,
        m.title AS movie_title,
        COUNT(t.id) AS tickets_count,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue
    FROM planner_movie m
    LEFT JOIN planner_cinemasession s ON s.movie_id = m.id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY m.id, m.title
    """,
    """
    CREATE VIEW view_session_schedule AS
    SELECT
        s.id AS session_id,
        s.starts_at AS starts_at,
        m.title AS movie_title,
        c.name AS cinema_name,
        h.name AS hall_name,
        s.price AS price,
        ss.name AS status_name,
        h.rows_count * h.seats_per_row AS capacity,
        COUNT(t.id) AS sold_tickets
    FROM planner_cinemasession s
    JOIN planner_movie m ON m.id = s.movie_id
    JOIN planner_hall h ON h.id = s.hall_id
    JOIN planner_cinema c ON c.id = h.cinema_id
    JOIN planner_sessionstatus ss ON ss.code = s.status
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY
        s.id, s.starts_at, m.title, c.name, h.name,
        s.price, ss.name, h.rows_count, h.seats_per_row
    ORDER BY s.starts_at
    """,
    """
    CREATE OR REPLACE FUNCTION fn_ticket_sale_audit()
    RETURNS trigger AS $$
    DECLARE
        v_movie_title varchar(200);
        v_starts_at timestamp with time zone;
    BEGIN
        SELECT m.title, s.starts_at
          INTO v_movie_title, v_starts_at
          FROM planner_cinemasession s
          JOIN planner_movie m ON m.id = s.movie_id
         WHERE s.id = NEW.session_id;

        INSERT INTO audit_log (
            event_type, entity, entity_id, movie_title, session_starts_at,
            seat_label, amount, message, created_at
        ) VALUES (
            'ticket_sale',
            'planner_ticket',
            NEW.id,
            v_movie_title,
            v_starts_at,
            format('ряд %s, место %s', NEW.row, NEW.seat_number),
            NEW.price,
            'Продан билет: ' || v_movie_title,
            NEW.created_at
        );
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql
    """,
    """
    DROP TRIGGER IF EXISTS trg_ticket_sale_audit ON planner_ticket
    """,
    """
    CREATE TRIGGER trg_ticket_sale_audit
    AFTER INSERT ON planner_ticket
    FOR EACH ROW EXECUTE FUNCTION fn_ticket_sale_audit()
    """,
)

DROP_SQLITE = (
    "DROP TRIGGER IF EXISTS trg_ticket_sale_audit",
    "DROP VIEW IF EXISTS view_session_schedule",
    "DROP VIEW IF EXISTS view_movie_stats",
)

DROP_POSTGRES = (
    "DROP TRIGGER IF EXISTS trg_ticket_sale_audit ON planner_ticket",
    "DROP FUNCTION IF EXISTS fn_ticket_sale_audit()",
    "DROP VIEW IF EXISTS view_session_schedule",
    "DROP VIEW IF EXISTS view_movie_stats",
)


def create_objects(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        statements = SQLITE_OBJECTS
    elif schema_editor.connection.vendor == "postgresql":
        statements = POSTGRES_OBJECTS
    else:
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


def drop_objects(apps, schema_editor):
    if schema_editor.connection.vendor == "sqlite":
        statements = DROP_SQLITE
    elif schema_editor.connection.vendor == "postgresql":
        statements = DROP_POSTGRES
    else:
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)


class Migration(migrations.Migration):

    dependencies = [
        ("planner", "0008_ticket_session_guards"),
    ]

    operations = [
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "event_type",
                    models.CharField(max_length=40, verbose_name="Тип события"),
                ),
                (
                    "entity",
                    models.CharField(max_length=40, verbose_name="Сущность"),
                ),
                (
                    "entity_id",
                    models.BigIntegerField(
                        blank=True,
                        null=True,
                        verbose_name="Идентификатор записи",
                    ),
                ),
                (
                    "movie_title",
                    models.CharField(
                        blank=True,
                        max_length=200,
                        verbose_name="Фильм",
                    ),
                ),
                (
                    "session_starts_at",
                    models.DateTimeField(
                        blank=True,
                        null=True,
                        verbose_name="Начало сеанса",
                    ),
                ),
                (
                    "seat_label",
                    models.CharField(
                        blank=True,
                        max_length=40,
                        verbose_name="Место",
                    ),
                ),
                (
                    "amount",
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        max_digits=10,
                        null=True,
                        verbose_name="Сумма",
                    ),
                ),
                (
                    "message",
                    models.TextField(blank=True, verbose_name="Сообщение"),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        verbose_name="Дата события",
                    ),
                ),
            ],
            options={
                "verbose_name": "Запись журнала",
                "verbose_name_plural": "Журнал событий",
                "db_table": "audit_log",
                "ordering": ["-created_at", "-id"],
                "indexes": [
                    models.Index(
                        fields=["event_type", "created_at"],
                        name="audit_event_created_idx",
                    )
                ],
            },
        ),
        migrations.RunPython(create_objects, drop_objects),
    ]
