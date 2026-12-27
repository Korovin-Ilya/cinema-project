-- Нормализация статусов для PostgreSQL.
-- Скрипт рассчитан на схему до миграции 0007: статусы хранятся
-- строками varchar, справочников ещё нет.
-- Выполнять в транзакции, предварительно сделав резервную копию.

BEGIN;

CREATE TABLE IF NOT EXISTS planner_moviestatus (
    id          bigserial PRIMARY KEY,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint NOT NULL DEFAULT 0 CHECK (sort_order >= 0)
);

CREATE TABLE IF NOT EXISTS planner_sessionstatus (
    id          bigserial PRIMARY KEY,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint NOT NULL DEFAULT 0 CHECK (sort_order >= 0)
);

CREATE TABLE IF NOT EXISTS planner_bookingstatus (
    id          bigserial PRIMARY KEY,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint NOT NULL DEFAULT 0 CHECK (sort_order >= 0)
);

INSERT INTO planner_moviestatus (code, name, sort_order) VALUES
    ('soon',    'Скоро в прокате', 10),
    ('now',     'В прокате',       20),
    ('archive', 'Архив',           30)
ON CONFLICT (code) DO NOTHING;

INSERT INTO planner_sessionstatus (code, name, sort_order) VALUES
    ('scheduled', 'Запланирован', 10),
    ('cancelled', 'Отменён',      20),
    ('completed', 'Завершён',     30)
ON CONFLICT (code) DO NOTHING;

INSERT INTO planner_bookingstatus (code, name, sort_order) VALUES
    ('pending',   'Ожидает подтверждения', 10),
    ('confirmed', 'Подтверждено',          20),
    ('cancelled', 'Отменено',              30)
ON CONFLICT (code) DO NOTHING;

-- Фильмы: текстовый статус заменяется внешним ключом на справочник.
ALTER TABLE planner_movie DROP CONSTRAINT IF EXISTS movie_status_valid;
ALTER TABLE planner_movie ADD COLUMN status_code varchar(20);
UPDATE planner_movie SET status_code = status;
ALTER TABLE planner_movie ALTER COLUMN status_code SET NOT NULL;
ALTER TABLE planner_movie DROP COLUMN status;
ALTER TABLE planner_movie RENAME COLUMN status_code TO status;
ALTER TABLE planner_movie ALTER COLUMN status SET DEFAULT 'soon';
ALTER TABLE planner_movie
    ADD CONSTRAINT movie_status_fk
    FOREIGN KEY (status) REFERENCES planner_moviestatus (code)
    ON DELETE RESTRICT ON UPDATE CASCADE;

-- Сеансы.
ALTER TABLE planner_cinemasession
    DROP CONSTRAINT IF EXISTS cinema_session_status_valid;
ALTER TABLE planner_cinemasession ADD COLUMN status_code varchar(20);
UPDATE planner_cinemasession SET status_code = status;
ALTER TABLE planner_cinemasession ALTER COLUMN status_code SET NOT NULL;
ALTER TABLE planner_cinemasession DROP COLUMN status;
ALTER TABLE planner_cinemasession RENAME COLUMN status_code TO status;
ALTER TABLE planner_cinemasession ALTER COLUMN status SET DEFAULT 'scheduled';
ALTER TABLE planner_cinemasession
    ADD CONSTRAINT cinema_session_status_fk
    FOREIGN KEY (status) REFERENCES planner_sessionstatus (code)
    ON DELETE RESTRICT ON UPDATE CASCADE;

-- Бронирования.
ALTER TABLE planner_booking DROP CONSTRAINT IF EXISTS booking_status_valid;
ALTER TABLE planner_booking ADD COLUMN status_code varchar(20);
UPDATE planner_booking SET status_code = status;
ALTER TABLE planner_booking ALTER COLUMN status_code SET NOT NULL;
ALTER TABLE planner_booking DROP COLUMN status;
ALTER TABLE planner_booking RENAME COLUMN status_code TO status;
ALTER TABLE planner_booking ALTER COLUMN status SET DEFAULT 'pending';
ALTER TABLE planner_booking
    ADD CONSTRAINT booking_status_fk
    FOREIGN KEY (status) REFERENCES planner_bookingstatus (code)
    ON DELETE RESTRICT ON UPDATE CASCADE;

CREATE INDEX IF NOT EXISTS movie_title_idx
    ON planner_movie (title);
CREATE INDEX IF NOT EXISTS movie_status_idx
    ON planner_movie (status);
CREATE INDEX IF NOT EXISTS movie_genre_idx
    ON planner_movie (genre_id);
CREATE INDEX IF NOT EXISTS movie_author_idx
    ON planner_movie (author_id);
CREATE INDEX IF NOT EXISTS movie_status_title_idx
    ON planner_movie (status, title);
CREATE INDEX IF NOT EXISTS movie_premiere_idx
    ON planner_movie (premiere_date);
CREATE INDEX IF NOT EXISTS session_starts_idx
    ON planner_cinemasession (starts_at);
CREATE INDEX IF NOT EXISTS session_movie_idx
    ON planner_cinemasession (movie_id);
CREATE INDEX IF NOT EXISTS session_hall_idx
    ON planner_cinemasession (hall_id);
CREATE INDEX IF NOT EXISTS session_status_idx
    ON planner_cinemasession (status);
CREATE INDEX IF NOT EXISTS session_movie_start_idx
    ON planner_cinemasession (movie_id, starts_at);
CREATE INDEX IF NOT EXISTS booking_user_idx
    ON planner_booking (user_id);
CREATE INDEX IF NOT EXISTS booking_session_idx
    ON planner_booking (session_id);
CREATE INDEX IF NOT EXISTS booking_status_idx
    ON planner_booking (status);
CREATE INDEX IF NOT EXISTS booking_status_created_idx
    ON planner_booking (status, created_at);
CREATE INDEX IF NOT EXISTS booking_user_created_idx
    ON planner_booking (user_id, created_at);

COMMIT;

-- Проверка результата:
-- SELECT m.title, s.name AS status
-- FROM planner_movie m JOIN planner_moviestatus s ON s.code = m.status;
