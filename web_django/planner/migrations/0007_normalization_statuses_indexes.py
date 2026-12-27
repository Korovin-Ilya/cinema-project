"""Нормализация статусов и индексы частого поиска.

Статусы фильмов, сеансов и бронирований выносятся в отдельные
справочные таблицы. Значения колонок сохраняются в прежнем виде,
поэтому REST API и клиенты продолжают получать строковые коды.
"""
from django.db import migrations, models

MOVIE_STATUSES = (
    ("soon", "Скоро в прокате", 10),
    ("now", "В прокате", 20),
    ("archive", "Архив", 30),
)
SESSION_STATUSES = (
    ("scheduled", "Запланирован", 10),
    ("cancelled", "Отменён", 20),
    ("completed", "Завершён", 30),
)
BOOKING_STATUSES = (
    ("pending", "Ожидает подтверждения", 10),
    ("confirmed", "Подтверждено", 20),
    ("cancelled", "Отменено", 30),
)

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

DROP_VIEWS = (
    "DROP TRIGGER IF EXISTS trg_ticket_bonus",
    "DROP TRIGGER IF EXISTS trg_ticket_seat_guard",
    "DROP VIEW IF EXISTS v_movie_stats",
    "DROP VIEW IF EXISTS v_cinema_revenue",
    "DROP VIEW IF EXISTS v_session_summary",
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


def seed_statuses(apps, schema_editor):
    for model_name, rows in (
        ("MovieStatus", MOVIE_STATUSES),
        ("SessionStatus", SESSION_STATUSES),
        ("BookingStatus", BOOKING_STATUSES),
    ):
        model = apps.get_model("planner", model_name)
        model.objects.bulk_create(
            [
                model(code=code, name=name, sort_order=order)
                for code, name, order in rows
            ]
        )


def drop_views(apps, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in DROP_VIEWS:
            cursor.execute(statement)


def create_views(apps, schema_editor):
    if schema_editor.connection.vendor != "sqlite":
        return
    with schema_editor.connection.cursor() as cursor:
        for statement in VIEWS + TRIGGERS:
            cursor.execute(statement)


def copy_statuses(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("UPDATE planner_movie SET status = legacy_status")
        cursor.execute(
            "UPDATE planner_cinemasession SET status = legacy_status"
        )
        cursor.execute("UPDATE planner_booking SET status = legacy_status")


class Migration(migrations.Migration):
    dependencies = [
        ("planner", "0006_postgres_cascade_rules"),
    ]

    operations = [
        migrations.CreateModel(
            name="MovieStatus",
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
                    "code",
                    models.CharField(
                        max_length=20, unique=True, verbose_name="Код статуса"
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        max_length=60, verbose_name="Название статуса"
                    ),
                ),
                (
                    "sort_order",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="Порядок"
                    ),
                ),
            ],
            options={
                "verbose_name": "Статус фильма",
                "verbose_name_plural": "Статусы фильмов",
                "ordering": ["sort_order", "code"],
            },
        ),
        migrations.CreateModel(
            name="SessionStatus",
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
                    "code",
                    models.CharField(
                        max_length=20, unique=True, verbose_name="Код статуса"
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        max_length=60, verbose_name="Название статуса"
                    ),
                ),
                (
                    "sort_order",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="Порядок"
                    ),
                ),
            ],
            options={
                "verbose_name": "Статус сеанса",
                "verbose_name_plural": "Статусы сеансов",
                "ordering": ["sort_order", "code"],
            },
        ),
        migrations.CreateModel(
            name="BookingStatus",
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
                    "code",
                    models.CharField(
                        max_length=20, unique=True, verbose_name="Код статуса"
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        max_length=60, verbose_name="Название статуса"
                    ),
                ),
                (
                    "sort_order",
                    models.PositiveSmallIntegerField(
                        default=0, verbose_name="Порядок"
                    ),
                ),
            ],
            options={
                "verbose_name": "Статус бронирования",
                "verbose_name_plural": "Статусы бронирования",
                "ordering": ["sort_order", "code"],
            },
        ),
        migrations.RunPython(seed_statuses, migrations.RunPython.noop),
        migrations.RunPython(drop_views, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name="movie",
            name="movie_status_valid",
        ),
        migrations.RemoveConstraint(
            model_name="cinemasession",
            name="cinema_session_status_valid",
        ),
        migrations.RemoveConstraint(
            model_name="booking",
            name="booking_status_valid",
        ),
        migrations.RenameField(
            model_name="movie",
            old_name="status",
            new_name="legacy_status",
        ),
        migrations.RenameField(
            model_name="cinemasession",
            old_name="status",
            new_name="legacy_status",
        ),
        migrations.RenameField(
            model_name="booking",
            old_name="status",
            new_name="legacy_status",
        ),
        migrations.AddField(
            model_name="movie",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="soon",
                null=True,
                on_delete=models.deletion.PROTECT,
                related_name="movies",
                to="planner.moviestatus",
                to_field="code",
                verbose_name="Статус",
            ),
        ),
        migrations.AddField(
            model_name="cinemasession",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="scheduled",
                null=True,
                on_delete=models.deletion.PROTECT,
                related_name="cinema_sessions",
                to="planner.sessionstatus",
                to_field="code",
                verbose_name="Статус",
            ),
        ),
        migrations.AddField(
            model_name="booking",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="pending",
                null=True,
                on_delete=models.deletion.PROTECT,
                related_name="bookings",
                to="planner.bookingstatus",
                to_field="code",
                verbose_name="Статус бронирования",
            ),
        ),
        migrations.RunPython(copy_statuses, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="movie",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="soon",
                on_delete=models.deletion.PROTECT,
                related_name="movies",
                to="planner.moviestatus",
                to_field="code",
                verbose_name="Статус",
            ),
        ),
        migrations.AlterField(
            model_name="cinemasession",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="scheduled",
                on_delete=models.deletion.PROTECT,
                related_name="cinema_sessions",
                to="planner.sessionstatus",
                to_field="code",
                verbose_name="Статус",
            ),
        ),
        migrations.AlterField(
            model_name="booking",
            name="status",
            field=models.ForeignKey(
                db_column="status",
                default="pending",
                on_delete=models.deletion.PROTECT,
                related_name="bookings",
                to="planner.bookingstatus",
                to_field="code",
                verbose_name="Статус бронирования",
            ),
        ),
        migrations.RemoveField(
            model_name="movie",
            name="legacy_status",
        ),
        migrations.RemoveField(
            model_name="cinemasession",
            name="legacy_status",
        ),
        migrations.RemoveField(
            model_name="booking",
            name="legacy_status",
        ),
        migrations.AddIndex(
            model_name="movie",
            index=models.Index(fields=["title"], name="movie_title_idx"),
        ),
        migrations.AddIndex(
            model_name="movie",
            index=models.Index(
                fields=["status", "title"], name="movie_status_title_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="movie",
            index=models.Index(
                fields=["premiere_date"], name="movie_premiere_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="cinemasession",
            index=models.Index(
                fields=["starts_at"], name="session_starts_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="cinemasession",
            index=models.Index(
                fields=["movie", "starts_at"], name="session_movie_start_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="booking",
            index=models.Index(
                fields=["status", "created_at"], name="booking_status_created_idx"
            ),
        ),
        migrations.AddIndex(
            model_name="booking",
            index=models.Index(
                fields=["user", "created_at"], name="booking_user_created_idx"
            ),
        ),
        migrations.RunPython(create_views, migrations.RunPython.noop),
    ]
