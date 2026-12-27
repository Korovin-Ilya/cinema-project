-- Нормализация статусов для SQLite.
-- SQLite не умеет менять тип колонки и добавлять внешний ключ
-- через ALTER TABLE, поэтому таблицы перестраиваются целиком.
-- Скрипт рассчитан на схему до миграции 0007.
-- Перед запуском сделайте резервную копию базы.

PRAGMA foreign_keys = OFF;
PRAGMA legacy_alter_table = ON;

BEGIN;

CREATE TABLE planner_moviestatus (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE planner_sessionstatus (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE planner_bookingstatus (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code        varchar(20) NOT NULL UNIQUE,
    name        varchar(60) NOT NULL,
    sort_order  smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

INSERT INTO planner_moviestatus (code, name, sort_order) VALUES
    ('soon',    'Скоро в прокате', 10),
    ('now',     'В прокате',       20),
    ('archive', 'Архив',           30);

INSERT INTO planner_sessionstatus (code, name, sort_order) VALUES
    ('scheduled', 'Запланирован', 10),
    ('cancelled', 'Отменён',      20),
    ('completed', 'Завершён',     30);

INSERT INTO planner_bookingstatus (code, name, sort_order) VALUES
    ('pending',   'Ожидает подтверждения', 10),
    ('confirmed', 'Подтверждено',          20),
    ('cancelled', 'Отменено',              30);

-- 1. Фильмы.
CREATE TABLE planner_movie_new (
    id              integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    title           varchar(200) NOT NULL,
    description     text NULL,
    duration        integer NOT NULL,
    premiere_date   datetime NULL,
    author_id       integer NOT NULL REFERENCES auth_user (id)
                    DEFERRABLE INITIALLY DEFERRED,
    genre_id        bigint NULL REFERENCES planner_genre (id)
                    DEFERRABLE INITIALLY DEFERRED,
    status          varchar(20) NOT NULL DEFAULT 'soon'
                    REFERENCES planner_moviestatus (code)
                    DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT movie_title_not_empty CHECK (NOT (title = '')),
    CONSTRAINT movie_duration_positive CHECK (duration >= 1)
);

INSERT INTO planner_movie_new
    (id, title, description, duration, premiere_date,
     author_id, genre_id, status)
SELECT
    id, title, description, duration, premiere_date,
    author_id, genre_id, status
FROM planner_movie;

DROP TABLE planner_movie;
ALTER TABLE planner_movie_new RENAME TO planner_movie;

-- 2. Сеансы.
CREATE TABLE planner_cinemasession_new (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    starts_at   datetime NOT NULL,
    price       decimal NOT NULL,
    created_at  datetime NOT NULL,
    movie_id    bigint NOT NULL REFERENCES planner_movie (id)
                DEFERRABLE INITIALLY DEFERRED,
    hall_id     bigint NOT NULL REFERENCES planner_hall (id)
                DEFERRABLE INITIALLY DEFERRED,
    status      varchar(20) NOT NULL DEFAULT 'scheduled'
                REFERENCES planner_sessionstatus (code)
                DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT unique_session_start_in_hall UNIQUE (hall_id, starts_at),
    CONSTRAINT cinema_session_price_nonnegative CHECK (price >= '0')
);

INSERT INTO planner_cinemasession_new
    (id, starts_at, price, created_at, movie_id, hall_id, status)
SELECT
    id, starts_at, price, created_at, movie_id, hall_id, status
FROM planner_cinemasession;

DROP TABLE planner_cinemasession;
ALTER TABLE planner_cinemasession_new RENAME TO planner_cinemasession;

-- 3. Бронирования.
CREATE TABLE planner_booking_new (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    created_at  datetime NOT NULL,
    user_id     integer NOT NULL REFERENCES auth_user (id)
                DEFERRABLE INITIALLY DEFERRED,
    session_id  bigint NOT NULL REFERENCES planner_cinemasession (id)
                DEFERRABLE INITIALLY DEFERRED,
    status      varchar(20) NOT NULL DEFAULT 'pending'
                REFERENCES planner_bookingstatus (code)
                DEFERRABLE INITIALLY DEFERRED
);

INSERT INTO planner_booking_new
    (id, created_at, user_id, session_id, status)
SELECT
    id, created_at, user_id, session_id, status
FROM planner_booking;

DROP TABLE planner_booking;
ALTER TABLE planner_booking_new RENAME TO planner_booking;

CREATE INDEX movie_title_idx ON planner_movie (title);
CREATE INDEX movie_status_idx ON planner_movie (status);
CREATE INDEX movie_genre_idx ON planner_movie (genre_id);
CREATE INDEX movie_author_idx ON planner_movie (author_id);
CREATE INDEX movie_status_title_idx ON planner_movie (status, title);
CREATE INDEX movie_premiere_idx ON planner_movie (premiere_date);
CREATE INDEX session_starts_idx ON planner_cinemasession (starts_at);
CREATE INDEX session_movie_idx ON planner_cinemasession (movie_id);
CREATE INDEX session_hall_idx ON planner_cinemasession (hall_id);
CREATE INDEX session_status_idx ON planner_cinemasession (status);
CREATE INDEX session_movie_start_idx ON planner_cinemasession (movie_id, starts_at);
CREATE INDEX booking_user_idx ON planner_booking (user_id);
CREATE INDEX booking_session_idx ON planner_booking (session_id);
CREATE INDEX booking_status_idx ON planner_booking (status);
CREATE INDEX booking_status_created_idx ON planner_booking (status, created_at);
CREATE INDEX booking_user_created_idx ON planner_booking (user_id, created_at);

COMMIT;

PRAGMA legacy_alter_table = OFF;
PRAGMA foreign_keys = ON;

-- После выполнения проверьте:
-- PRAGMA foreign_key_check;
-- SELECT m.title, s.name FROM planner_movie m
-- JOIN planner_moviestatus s ON s.code = m.status;
