-- Сводные представления и журнал продаж билетов для SQLite.
-- Скрипт можно выполнять после миграции 0009 или на совместимой схеме.
-- Перед запуском рекомендуется сделать резервную копию базы данных.

CREATE TABLE IF NOT EXISTS audit_log (
    id                integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    event_type        varchar(40) NOT NULL,
    entity            varchar(40) NOT NULL,
    entity_id         bigint NULL,
    movie_title       varchar(200) NOT NULL,
    session_starts_at datetime NULL,
    seat_label        varchar(40) NOT NULL,
    amount            decimal NULL,
    message           text NOT NULL,
    created_at        datetime NOT NULL
);

CREATE INDEX IF NOT EXISTS audit_event_created_idx
    ON audit_log (event_type, created_at);

DROP TRIGGER IF EXISTS trg_ticket_sale_audit;
DROP VIEW IF EXISTS view_session_schedule;
DROP VIEW IF EXISTS view_movie_stats;

CREATE VIEW view_movie_stats AS
SELECT
    m.id AS movie_id,
    m.title AS movie_title,
    COUNT(t.id) AS tickets_count,
    ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue
FROM planner_movie m
LEFT JOIN planner_cinemasession s ON s.movie_id = m.id
LEFT JOIN planner_ticket t ON t.session_id = s.id
GROUP BY m.id, m.title;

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
ORDER BY s.starts_at;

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
END;

-- Проверка:
-- SELECT * FROM view_movie_stats ORDER BY revenue DESC;
-- SELECT * FROM view_session_schedule ORDER BY starts_at;
-- SELECT * FROM audit_log ORDER BY id DESC LIMIT 5;
