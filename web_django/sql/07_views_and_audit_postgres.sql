-- Сводные представления и журнал продаж билетов для PostgreSQL.
-- Скрипт можно выполнять после миграции 0009 или на совместимой схеме.
-- Перед запуском рекомендуется сделать резервную копию базы данных.

CREATE TABLE IF NOT EXISTS audit_log (
    id                bigserial PRIMARY KEY,
    event_type        varchar(40) NOT NULL,
    entity            varchar(40) NOT NULL,
    entity_id         bigint NULL,
    movie_title       varchar(200) NOT NULL DEFAULT '',
    session_starts_at timestamp with time zone NULL,
    seat_label        varchar(40) NOT NULL DEFAULT '',
    amount            numeric(10, 2) NULL,
    message           text NOT NULL DEFAULT '',
    created_at        timestamp with time zone NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS audit_event_created_idx
    ON audit_log (event_type, created_at);

DROP TRIGGER IF EXISTS trg_ticket_sale_audit ON planner_ticket;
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
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_ticket_sale_audit
AFTER INSERT ON planner_ticket
FOR EACH ROW EXECUTE FUNCTION fn_ticket_sale_audit();

-- Проверка:
-- SELECT * FROM view_movie_stats ORDER BY revenue DESC;
-- SELECT * FROM view_session_schedule ORDER BY starts_at;
-- SELECT * FROM audit_log ORDER BY id DESC LIMIT 5;
