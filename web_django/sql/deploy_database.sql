-- =====================================================================
-- deploy_database.sql
-- Развёртывание базы данных информационной системы «Кинотеатр» с нуля.
--
-- СУБД: SQLite 3.50.4, совместимо с SQLite 3.35 и новее.
-- Назначение: создать служебные таблицы Django, предметные таблицы,
-- справочники статусов, индексы, представления и триггеры, а затем
-- наполнить основные таблицы реалистичными тестовыми данными.
--
-- Запуск из папки web_django:
--     sqlite3 cinema_deploy.sqlite3 < sql/deploy_database.sql
-- либо из Python:
--     connection.executescript(path.read_text(encoding="utf-8"))
--
-- Скрипт рассчитан на новую пустую базу. Повторный запуск пересоздаёт
-- схему: в начале удаляются представления, триггеры и таблицы.
--
-- Учётные записи тестовых пользователей:
--     admin   / admin12345   суперпользователь и сотрудник
--     manager / cinema123    сотрудник
--     anna, ivan, olga, petr, maria, sergey, elena, dmitry,
--     ksenia, artem, sofia, nikita, vera, pavel / cinema123
--
-- Даты и время хранятся в UTC, часовой пояс проекта Europe/Moscow.
-- =====================================================================

PRAGMA foreign_keys = OFF;
PRAGMA legacy_alter_table = OFF;

BEGIN;

-- =====================================================================
-- 1. Удаление прежних объектов. Порядок обратен порядку создания.
-- =====================================================================

DROP TRIGGER IF EXISTS trg_ticket_sale_audit;
DROP TRIGGER IF EXISTS trg_ticket_seat_guard;
DROP TRIGGER IF EXISTS trg_ticket_bonus;
DROP TRIGGER IF EXISTS trg_ticket_booking_session_guard;
DROP TRIGGER IF EXISTS trg_ticket_booking_session_update_guard;
DROP TRIGGER IF EXISTS trg_booking_session_guard;

DROP VIEW IF EXISTS view_session_schedule;
DROP VIEW IF EXISTS view_movie_stats;
DROP VIEW IF EXISTS v_session_summary;
DROP VIEW IF EXISTS v_cinema_revenue;
DROP VIEW IF EXISTS v_movie_stats;

DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS planner_ticket;
DROP TABLE IF EXISTS planner_booking;
DROP TABLE IF EXISTS planner_customerprofile;
DROP TABLE IF EXISTS planner_review;
DROP TABLE IF EXISTS planner_movie_tags;
DROP TABLE IF EXISTS planner_cinemasession;
DROP TABLE IF EXISTS planner_movie;
DROP TABLE IF EXISTS planner_hall;
DROP TABLE IF EXISTS planner_cinema;
DROP TABLE IF EXISTS planner_genre;
DROP TABLE IF EXISTS planner_tag;
DROP TABLE IF EXISTS planner_bookingstatus;
DROP TABLE IF EXISTS planner_sessionstatus;
DROP TABLE IF EXISTS planner_moviestatus;
DROP TABLE IF EXISTS auth_user_user_permissions;
DROP TABLE IF EXISTS auth_group_permissions;
DROP TABLE IF EXISTS auth_user_groups;
DROP TABLE IF EXISTS django_admin_log;
DROP TABLE IF EXISTS django_session;
DROP TABLE IF EXISTS auth_permission;
DROP TABLE IF EXISTS auth_group;
DROP TABLE IF EXISTS django_content_type;
DROP TABLE IF EXISTS django_migrations;
DROP TABLE IF EXISTS auth_user;

-- =====================================================================
-- 2. Служебные таблицы Django. Без них проект не запускается:
--    auth_user хранит пользователей, django_migrations — историю миграций.
-- =====================================================================

CREATE TABLE django_migrations (
    id      integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    app     varchar(255) NOT NULL,
    name    varchar(255) NOT NULL,
    applied datetime NOT NULL
);

CREATE TABLE django_content_type (
    id        integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    app_label varchar(100) NOT NULL,
    model     varchar(100) NOT NULL
);

CREATE TABLE auth_user (
    id           integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    password     varchar(128) NOT NULL,
    last_login   datetime NULL,
    is_superuser bool NOT NULL,
    username     varchar(150) NOT NULL UNIQUE,
    last_name    varchar(150) NOT NULL,
    email        varchar(254) NOT NULL,
    is_staff     bool NOT NULL,
    is_active    bool NOT NULL,
    date_joined  datetime NOT NULL,
    first_name   varchar(150) NOT NULL
);

CREATE TABLE auth_group (
    id   integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    name varchar(150) NOT NULL UNIQUE
);

CREATE TABLE auth_permission (
    id              integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    content_type_id integer NOT NULL REFERENCES django_content_type (id)
                    DEFERRABLE INITIALLY DEFERRED,
    codename        varchar(100) NOT NULL,
    name            varchar(255) NOT NULL
);

CREATE TABLE auth_user_groups (
    id       integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    user_id  integer NOT NULL REFERENCES auth_user (id)
             DEFERRABLE INITIALLY DEFERRED,
    group_id integer NOT NULL REFERENCES auth_group (id)
             DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE auth_user_user_permissions (
    id            integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    user_id       integer NOT NULL REFERENCES auth_user (id)
                  DEFERRABLE INITIALLY DEFERRED,
    permission_id integer NOT NULL REFERENCES auth_permission (id)
                  DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE auth_group_permissions (
    id            integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    group_id      integer NOT NULL REFERENCES auth_group (id)
                  DEFERRABLE INITIALLY DEFERRED,
    permission_id integer NOT NULL REFERENCES auth_permission (id)
                  DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE django_admin_log (
    id              integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    object_id       text NULL,
    object_repr     varchar(200) NOT NULL,
    action_flag     smallint unsigned NOT NULL CHECK (action_flag >= 0),
    change_message  text NOT NULL,
    content_type_id integer NULL REFERENCES django_content_type (id)
                    DEFERRABLE INITIALLY DEFERRED,
    user_id         integer NOT NULL REFERENCES auth_user (id)
                    DEFERRABLE INITIALLY DEFERRED,
    action_time     datetime NOT NULL
);

CREATE TABLE django_session (
    session_key  varchar(40) NOT NULL PRIMARY KEY,
    session_data text NOT NULL,
    expire_date  datetime NOT NULL
);

CREATE UNIQUE INDEX auth_permission_content_type_id_codename_01ab375a_uniq
    ON auth_permission (content_type_id, codename);
CREATE INDEX auth_permission_content_type_id_2f476e4b
    ON auth_permission (content_type_id);
CREATE INDEX auth_user_groups_group_id_97559544 ON auth_user_groups (group_id);
CREATE INDEX auth_user_groups_user_id_6a12ed8b ON auth_user_groups (user_id);
CREATE UNIQUE INDEX auth_user_groups_user_id_group_id_94350c0c_uniq
    ON auth_user_groups (user_id, group_id);
CREATE INDEX auth_user_user_permissions_permission_id_1fbb5f2c
    ON auth_user_user_permissions (permission_id);
CREATE INDEX auth_user_user_permissions_user_id_a95ead1b
    ON auth_user_user_permissions (user_id);
CREATE UNIQUE INDEX auth_user_user_permissions_user_id_permission_id_14a6b632_uniq
    ON auth_user_user_permissions (user_id, permission_id);
CREATE INDEX auth_group_permissions_group_id_b120cbf9
    ON auth_group_permissions (group_id);
CREATE INDEX auth_group_permissions_permission_id_84c5c92e
    ON auth_group_permissions (permission_id);
CREATE UNIQUE INDEX auth_group_permissions_group_id_permission_id_0cd325b0_uniq
    ON auth_group_permissions (group_id, permission_id);
CREATE INDEX django_admin_log_content_type_id_c4bce8eb
    ON django_admin_log (content_type_id);
CREATE INDEX django_admin_log_user_id_c564eba6 ON django_admin_log (user_id);

-- =====================================================================
-- 3. Справочники. Статусы вынесены в отдельные таблицы, чтобы коды
--    не дублировались в предметных таблицах и допускали расширение.
-- =====================================================================

CREATE TABLE planner_moviestatus (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code       varchar(20) NOT NULL UNIQUE,
    name       varchar(60) NOT NULL,
    sort_order smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE planner_sessionstatus (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code       varchar(20) NOT NULL UNIQUE,
    name       varchar(60) NOT NULL,
    sort_order smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE planner_bookingstatus (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    code       varchar(20) NOT NULL UNIQUE,
    name       varchar(60) NOT NULL,
    sort_order smallint unsigned NOT NULL CHECK (sort_order >= 0)
);

CREATE TABLE planner_genre (
    id       integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    name     varchar(100) NOT NULL,
    owner_id integer NOT NULL REFERENCES auth_user (id)
             DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT unique_genre_name_per_owner UNIQUE (owner_id, name),
    CONSTRAINT genre_name_not_empty CHECK (NOT (name = ''))
);

CREATE TABLE planner_tag (
    id   integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    name varchar(50) NOT NULL UNIQUE,
    CONSTRAINT tag_name_not_empty CHECK (NOT (name = ''))
);

-- =====================================================================
-- 4. Предметные таблицы.
-- =====================================================================

CREATE TABLE planner_cinema (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    name       varchar(150) NOT NULL,
    address    varchar(255) NOT NULL,
    phone      varchar(30) NOT NULL,
    is_active  bool NOT NULL,
    created_at datetime NOT NULL,
    CONSTRAINT cinema_name_address_not_empty
        CHECK (NOT (name = '') AND NOT (address = ''))
);

CREATE TABLE planner_hall (
    id            integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    name          varchar(100) NOT NULL,
    rows_count    smallint unsigned NOT NULL CHECK (rows_count >= 0),
    seats_per_row smallint unsigned NOT NULL CHECK (seats_per_row >= 0),
    is_active     bool NOT NULL,
    cinema_id     bigint NOT NULL REFERENCES planner_cinema (id)
                  DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT unique_hall_name_per_cinema UNIQUE (cinema_id, name),
    CONSTRAINT hall_dimensions_positive
        CHECK (rows_count >= 1 AND seats_per_row >= 1),
    CONSTRAINT hall_name_not_empty CHECK (NOT (name = ''))
);

CREATE TABLE planner_movie (
    id            integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    title         varchar(200) NOT NULL,
    description   text NULL,
    duration      integer NOT NULL,
    premiere_date datetime NULL,
    author_id     integer NOT NULL REFERENCES auth_user (id)
                  DEFERRABLE INITIALLY DEFERRED,
    genre_id      bigint NULL REFERENCES planner_genre (id)
                  DEFERRABLE INITIALLY DEFERRED,
    status        varchar(20) NOT NULL REFERENCES planner_moviestatus (code)
                  DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT movie_title_not_empty CHECK (NOT (title = '')),
    CONSTRAINT movie_duration_positive CHECK (duration >= 1)
);

CREATE TABLE planner_movie_tags (
    id       integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    movie_id bigint NOT NULL REFERENCES planner_movie (id)
             DEFERRABLE INITIALLY DEFERRED,
    tag_id   bigint NOT NULL REFERENCES planner_tag (id)
             DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE planner_review (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    text       text NOT NULL,
    created_at datetime NOT NULL,
    author_id  integer NOT NULL REFERENCES auth_user (id)
               DEFERRABLE INITIALLY DEFERRED,
    movie_id   bigint NOT NULL REFERENCES planner_movie (id)
               DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT review_text_not_empty CHECK (NOT (text = ''))
);

CREATE TABLE planner_cinemasession (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    starts_at  datetime NOT NULL,
    price      decimal NOT NULL,
    created_at datetime NOT NULL,
    movie_id   bigint NOT NULL REFERENCES planner_movie (id)
               DEFERRABLE INITIALLY DEFERRED,
    hall_id    bigint NOT NULL REFERENCES planner_hall (id)
               DEFERRABLE INITIALLY DEFERRED,
    status     varchar(20) NOT NULL REFERENCES planner_sessionstatus (code)
               DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT unique_session_start_in_hall UNIQUE (hall_id, starts_at),
    CONSTRAINT cinema_session_price_nonnegative CHECK (price >= '0')
);

CREATE TABLE planner_booking (
    id         integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    created_at datetime NOT NULL,
    user_id    integer NOT NULL REFERENCES auth_user (id)
               DEFERRABLE INITIALLY DEFERRED,
    session_id bigint NOT NULL REFERENCES planner_cinemasession (id)
               DEFERRABLE INITIALLY DEFERRED,
    status     varchar(20) NOT NULL REFERENCES planner_bookingstatus (code)
               DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE planner_ticket (
    id          integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    row         smallint unsigned NOT NULL CHECK (row >= 0),
    seat_number smallint unsigned NOT NULL CHECK (seat_number >= 0),
    price       decimal NOT NULL,
    created_at  datetime NOT NULL,
    booking_id  bigint NOT NULL REFERENCES planner_booking (id)
                DEFERRABLE INITIALLY DEFERRED,
    session_id  bigint NOT NULL REFERENCES planner_cinemasession (id)
                DEFERRABLE INITIALLY DEFERRED,
    CONSTRAINT unique_seat_per_cinema_session
        UNIQUE (session_id, row, seat_number),
    CONSTRAINT ticket_seat_and_price_valid
        CHECK (row >= 1 AND seat_number >= 1 AND price >= '0')
);

CREATE TABLE planner_customerprofile (
    id           integer NOT NULL PRIMARY KEY AUTOINCREMENT,
    phone        varchar(30) NOT NULL,
    bonus_points integer unsigned NOT NULL CHECK (bonus_points >= 0),
    user_id      integer NOT NULL UNIQUE REFERENCES auth_user (id)
                 DEFERRABLE INITIALLY DEFERRED
);

CREATE TABLE audit_log (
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

-- =====================================================================
-- 5. Индексы. Ускоряют поиск по названию, фильтры статусов,
--    выборку сеансов по времени и соединения по внешним ключам.
-- =====================================================================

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
CREATE INDEX session_movie_start_idx
    ON planner_cinemasession (movie_id, starts_at);

CREATE INDEX booking_user_idx ON planner_booking (user_id);
CREATE INDEX booking_session_idx ON planner_booking (session_id);
CREATE INDEX booking_status_idx ON planner_booking (status);
CREATE INDEX booking_status_created_idx ON planner_booking (status, created_at);
CREATE INDEX booking_user_created_idx ON planner_booking (user_id, created_at);

CREATE INDEX planner_genre_owner_id_32b13238 ON planner_genre (owner_id);
CREATE INDEX planner_hall_cinema_id_b18c6e90 ON planner_hall (cinema_id);
CREATE INDEX planner_movie_tags_movie_id_94d3c0cc
    ON planner_movie_tags (movie_id);
CREATE INDEX planner_movie_tags_tag_id_7575de56 ON planner_movie_tags (tag_id);
CREATE UNIQUE INDEX planner_movie_tags_movie_id_tag_id_418bed00_uniq
    ON planner_movie_tags (movie_id, tag_id);
CREATE INDEX planner_review_author_id_2abd0bf3 ON planner_review (author_id);
CREATE INDEX planner_review_movie_id_d85b33ed ON planner_review (movie_id);
CREATE INDEX planner_ticket_booking_id_bcec5bc9 ON planner_ticket (booking_id);
CREATE INDEX planner_ticket_session_id_95064f04 ON planner_ticket (session_id);
CREATE INDEX audit_event_created_idx ON audit_log (event_type, created_at);

-- =====================================================================
-- 6. Представления. Сводки, которые используют веб-сайт, панель
--    администратора и SQL-клиенты.
-- =====================================================================

CREATE VIEW v_movie_stats AS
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
    GROUP BY m.id;

CREATE VIEW v_cinema_revenue AS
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
    GROUP BY c.id;

CREATE VIEW v_session_summary AS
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
        ROUND(COUNT(t.id) * 100.0 / (h.rows_count * h.seats_per_row), 1)
            AS occupancy_pct,
        ROUND(COALESCE(SUM(t.price), 0), 2) AS revenue
    FROM planner_cinemasession s
    JOIN planner_movie m ON m.id = s.movie_id
    JOIN planner_hall h ON h.id = s.hall_id
    JOIN planner_cinema c ON c.id = h.cinema_id
    LEFT JOIN planner_ticket t ON t.session_id = s.id
    GROUP BY s.id;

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

-- =====================================================================
-- 7. Триггеры. Создаются до загрузки данных, поэтому тестовые
--    вставки проверяются теми же правилами, что и рабочая нагрузка.
-- =====================================================================

CREATE TRIGGER trg_ticket_seat_guard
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
END;

CREATE TRIGGER trg_ticket_booking_session_guard
BEFORE INSERT ON planner_ticket
FOR EACH ROW
WHEN NEW.session_id != (
    SELECT session_id FROM planner_booking WHERE id = NEW.booking_id
)
BEGIN
    SELECT RAISE(ABORT, 'Сеанс билета не совпадает с сеансом бронирования');
END;

CREATE TRIGGER trg_ticket_booking_session_update_guard
BEFORE UPDATE OF booking_id, session_id ON planner_ticket
FOR EACH ROW
WHEN NEW.session_id != (
    SELECT session_id FROM planner_booking WHERE id = NEW.booking_id
)
BEGIN
    SELECT RAISE(ABORT, 'Сеанс билета не совпадает с сеансом бронирования');
END;

CREATE TRIGGER trg_booking_session_guard
BEFORE UPDATE OF session_id ON planner_booking
FOR EACH ROW
WHEN EXISTS (
    SELECT 1 FROM planner_ticket
    WHERE booking_id = OLD.id AND session_id != NEW.session_id
)
BEGIN
    SELECT RAISE(ABORT, 'Нельзя сменить сеанс брони с проданными билетами');
END;

CREATE TRIGGER trg_ticket_bonus
AFTER INSERT ON planner_ticket
FOR EACH ROW
BEGIN
    UPDATE planner_customerprofile
    SET bonus_points = bonus_points + CAST(NEW.price / 100 AS INTEGER)
    WHERE user_id = (
        SELECT user_id FROM planner_booking WHERE id = NEW.booking_id
    );
END;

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

-- =====================================================================
-- 8. Тестовые данные. Пользователи.
-- =====================================================================

INSERT INTO auth_user
    (id, password, last_login, is_superuser, username, last_name, email,
     is_staff, is_active, date_joined, first_name)
VALUES
    (1,
     'pbkdf2_sha256$1500000$NrOywfz2LpWbh2Cewd1n0y$qcavczt3gxZq2MDc6kUYrRD1HPTk39L6TCHSmnsSbWI=',
     NULL, 1, 'admin', 'Системы', 'admin@cinema.local', 1, 1,
     '2026-11-01 06:00:00', 'Администратор'),
    (2,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'manager', 'Соколова', 'manager@cinema.local', 1, 1,
     '2026-11-01 06:10:00', 'Ирина'),
    (3,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'anna', 'Морозова', 'anna@example.com', 0, 1,
     '2026-11-02 07:00:00', 'Анна'),
    (4,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'ivan', 'Петров', 'ivan@example.com', 0, 1,
     '2026-11-03 07:15:00', 'Иван'),
    (5,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'olga', 'Кузнецова', 'olga@example.com', 0, 1,
     '2026-11-04 08:00:00', 'Ольга'),
    (6,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'petr', 'Смирнов', 'petr@example.com', 0, 1,
     '2026-11-05 08:30:00', 'Пётр'),
    (7,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'maria', 'Волкова', 'maria@example.com', 0, 1,
     '2026-11-06 09:00:00', 'Мария'),
    (8,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'sergey', 'Новиков', 'sergey@example.com', 0, 1,
     '2026-11-07 09:30:00', 'Сергей'),
    (9,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'elena', 'Фёдорова', 'elena@example.com', 0, 1,
     '2026-11-08 10:00:00', 'Елена'),
    (10,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'dmitry', 'Орлов', 'dmitry@example.com', 0, 1,
     '2026-11-09 10:30:00', 'Дмитрий'),
    (11,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'ksenia', 'Белова', 'ksenia@example.com', 0, 1,
     '2026-11-10 11:00:00', 'Ксения'),
    (12,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'artem', 'Зайцев', 'artem@example.com', 0, 1,
     '2026-11-11 11:30:00', 'Артём'),
    (13,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'sofia', 'Лебедева', 'sofia@example.com', 0, 1,
     '2026-11-12 12:00:00', 'София'),
    (14,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'nikita', 'Егоров', 'nikita@example.com', 0, 1,
     '2026-11-13 12:30:00', 'Никита'),
    (15,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'vera', 'Павлова', 'vera@example.com', 0, 1,
     '2026-11-14 13:00:00', 'Вера'),
    (16,
     'pbkdf2_sha256$1500000$xh6Sdo5jEI02CE4fcIMWo6$2I+ENBf1EyiWzP2+wfFbXajqED6AiJ65jJ7MPcGbztk=',
     NULL, 0, 'pavel', 'Никитин', 'pavel@example.com', 0, 1,
     '2026-11-15 13:30:00', 'Павел');

-- =====================================================================
-- 9. Справочники статусов.
-- =====================================================================

INSERT INTO planner_moviestatus (id, code, name, sort_order) VALUES
    (1, 'soon',    'Скоро в прокате', 10),
    (2, 'now',     'В прокате',       20),
    (3, 'archive', 'Архив',           30);

INSERT INTO planner_sessionstatus (id, code, name, sort_order) VALUES
    (1, 'scheduled', 'Запланирован', 10),
    (2, 'cancelled', 'Отменён',      20),
    (3, 'completed', 'Завершён',     30);

INSERT INTO planner_bookingstatus (id, code, name, sort_order) VALUES
    (1, 'pending',   'Ожидает подтверждения', 10),
    (2, 'confirmed', 'Подтверждено',          20),
    (3, 'cancelled', 'Отменено',              30);

-- =====================================================================
-- 10. Жанры и теги.
-- =====================================================================

INSERT INTO planner_genre (id, name, owner_id) VALUES
    (1,  'Боевик',         1),
    (2,  'Драма',          1),
    (3,  'Комедия',        1),
    (4,  'Фантастика',     1),
    (5,  'Триллер',        1),
    (6,  'Приключения',    2),
    (7,  'Мелодрама',      2),
    (8,  'Детектив',       2),
    (9,  'Ужасы',          2),
    (10, 'Анимация',       1),
    (11, 'Документальный', 1),
    (12, 'Исторический',   1),
    (13, 'Семейный',       2),
    (14, 'Криминал',       2),
    (15, 'Биография',      2);

INSERT INTO planner_tag (id, name) VALUES
    (1,  'премьера'),
    (2,  'IMAX'),
    (3,  '3D'),
    (4,  'для детей'),
    (5,  'для всей семьи'),
    (6,  'классика'),
    (7,  'новинка'),
    (8,  'экранизация'),
    (9,  'ремейк'),
    (10, 'оскар'),
    (11, 'фестивальное'),
    (12, 'российское'),
    (13, 'голливуд'),
    (14, 'атмосферное'),
    (15, 'длинное');

-- =====================================================================
-- 11. Фильмы и связи с тегами.
-- =====================================================================

INSERT INTO planner_movie
    (id, title, description, duration, premiere_date, author_id, genre_id, status)
VALUES
    (1, 'Северное сияние',
     'Полярная экспедиция, которая перевернула судьбы четырёх незнакомцев.',
     118, '2026-11-28 07:00:00', 1, 2, 'now'),
    (2, 'Формула смеха',
     'Молодой стендап-комик находит формулу идеальной шутки и теряет покой.',
     96, '2026-11-20 07:00:00', 1, 3, 'now'),
    (3, 'Тихий океан',
     'Яхтсмен в одиночку пересекает океан и встречает шторм столетия.',
     124, '2026-12-03 07:00:00', 2, 6, 'now'),
    (4, 'Город из стекла',
     'Следователь распутывает исчезновение архитектора в почти прозрачном городе.',
     108, '2026-12-05 07:00:00', 1, 5, 'now'),
    (5, 'Последний рейс',
     'Экипаж грузового лайнера получает приказ, который нельзя выполнить.',
     132, '2026-11-25 07:00:00', 2, 1, 'now'),
    (6, 'Звёздный мост',
     'Инженеры строят переход между орбитами и находят следы древней цивилизации.',
     140, '2026-12-18 07:00:00', 1, 4, 'soon'),
    (7, 'Дом на холме',
     'Семейная сага о трёх поколениях, которые возвращаются в родовой дом.',
     112, '2025-10-10 07:00:00', 1, 2, 'archive'),
    (8, 'Пираты Балтики',
     'Приключенческая история о торговом капитане и дерзкой команде.',
     127, '2025-07-15 07:00:00', 2, 6, 'archive'),
    (9, 'Ночь в опере',
     'Комедия о том, как пожарный случайно выходит на сцену вместо тенора.',
     101, '2025-12-01 07:00:00', 1, 3, 'archive'),
    (10, 'Секрет старого парка',
     'Дети находят в парке механический театр и раскрывают тайну города.',
     92, '2026-12-01 07:00:00', 1, 13, 'now'),
    (11, 'Красная линия',
     'Криминальный репортёр получает анонимную плёнку с записью преступления.',
     115, '2026-11-29 07:00:00', 2, 14, 'now'),
    (12, 'Ветер перемен',
     'История двух архитекторов, которые строят город и заново учатся любить.',
     104, '2026-12-24 07:00:00', 1, 7, 'soon'),
    (13, 'Хроники севера',
     'Летопись торгового пути, соединившего три северных княжества.',
     148, '2026-12-26 07:00:00', 2, 12, 'soon'),
    (14, 'Кот и звёзды',
     'Анимационная сказка о коте, который отправился собирать упавшие звёзды.',
     88, '2026-11-30 07:00:00', 1, 10, 'now'),
    (15, 'Путь самурая',
     'Классическая история о верности, чести и цене выбранной дороги.',
     136, '2025-03-20 07:00:00', 2, 1, 'archive'),
    (16, 'Остров молчания',
     'Команда спасателей находит остров, где не звучит ни одно слово.',
     99, '2026-12-04 07:00:00', 1, 9, 'now'),
    (17, 'Человек дождя',
     'Биография инженера, который научил город жить с большой водой.',
     121, '2025-09-12 07:00:00', 1, 15, 'archive'),
    (18, 'Марс зовёт',
     'Документальный фильм о подготовке первой марсианской экспедиции.',
     74, '2026-12-20 07:00:00', 2, 11, 'soon');

INSERT INTO planner_movie_tags (movie_id, tag_id) VALUES
    (1, 1), (1, 14),
    (2, 7), (2, 12),
    (3, 2), (3, 14),
    (4, 1), (4, 7),
    (5, 3), (5, 14),
    (6, 2), (6, 7),
    (7, 6), (7, 14),
    (8, 6), (8, 8),
    (9, 6), (9, 10),
    (10, 4), (10, 5),
    (11, 1), (11, 7),
    (12, 7), (12, 11),
    (13, 8), (13, 15),
    (14, 4), (14, 5),
    (15, 6), (15, 9),
    (16, 7), (16, 14),
    (17, 10), (17, 15),
    (18, 11), (18, 15);

-- =====================================================================
-- 12. Кинотеатры и залы.
-- =====================================================================

INSERT INTO planner_cinema
    (id, name, address, phone, is_active, created_at)
VALUES
    (1,  'Аврора',      'пр. Ленина, 45',            '+7 495 100-10-01', 1, '2026-10-01 06:00:00'),
    (2,  'Космос',      'ул. Гагарина, 12',          '+7 495 100-10-02', 1, '2026-10-01 06:10:00'),
    (3,  'Победа',      'пл. Мира, 3',               '+7 495 100-10-03', 1, '2026-10-01 06:20:00'),
    (4,  'Заря',        'ул. Строителей, 8',         '+7 495 100-10-04', 1, '2026-10-02 06:00:00'),
    (5,  'Меридиан',    'пр. Победы, 21',            '+7 495 100-10-05', 1, '2026-10-02 06:10:00'),
    (6,  'Октябрь',     'ул. Советская, 14',         '+7 495 100-10-06', 1, '2026-10-03 06:00:00'),
    (7,  'Ривьера',     'наб. Реки, 7',              '+7 495 100-10-07', 1, '2026-10-03 06:10:00'),
    (8,  'Синема Парк', 'ТРЦ Галерея, 3 этаж',       '+7 495 100-10-08', 1, '2026-10-04 06:00:00'),
    (9,  'Люксор',      'ТРЦ Молл, 2 этаж',          '+7 495 100-10-09', 1, '2026-10-04 06:10:00'),
    (10, 'Формула',     'ул. Кирова, 33',            '+7 495 100-10-10', 1, '2026-10-05 06:00:00'),
    (11, 'Иллюзион',    'ул. Чехова, 5',             '+7 495 100-10-11', 1, '2026-10-05 06:10:00'),
    (12, 'Смена',       'ул. Горького, 19',          '+7 495 100-10-12', 0, '2026-10-06 06:00:00'),
    (13, 'Юбилейный',   'пр. Космонавтов, 40',       '+7 495 100-10-13', 1, '2026-10-06 06:10:00'),
    (14, 'Панорама',    'ул. Лесная, 2',             '+7 495 100-10-14', 1, '2026-10-07 06:00:00'),
    (15, 'Мираж',       'ул. Волжская, 11',          '+7 495 100-10-15', 1, '2026-10-07 06:10:00');

INSERT INTO planner_hall
    (id, name, rows_count, seats_per_row, is_active, cinema_id)
VALUES
    (1,  'Красный зал',   12, 16, 1, 1),
    (2,  'Синий зал',     10, 14, 1, 1),
    (3,  'Зал 1',         14, 18, 1, 2),
    (4,  'Зал 2',         10, 12, 1, 2),
    (5,  'Большой зал',   15, 20, 1, 3),
    (6,  'Зал А',          9, 12, 1, 4),
    (7,  'Зал 1',         11, 14, 1, 5),
    (8,  'Зал 2',          8, 10, 1, 5),
    (9,  'Основной зал',  13, 16, 1, 6),
    (10, 'Зал у воды',    10, 15, 1, 7),
    (11, 'IMAX',          13, 18, 1, 8),
    (12, 'Зал 1',          9, 11, 1, 9),
    (13, 'Зал 1',         12, 15, 1, 10),
    (14, 'Малый зал',      7,  9, 1, 11),
    (15, 'Зал 1',         10, 12, 0, 12),
    (16, 'Большой зал',   14, 17, 1, 13),
    (17, 'Зал 1',          8, 12, 1, 14),
    (18, 'Зал 1',          9, 13, 1, 15);

-- =====================================================================
-- 13. Сеансы. Время указано в UTC, местное время Москвы на три часа
--     больше. Часть сеансов отменена, чтобы проверить фильтры статусов.
-- =====================================================================

INSERT INTO planner_cinemasession
    (id, starts_at, price, created_at, movie_id, hall_id, status)
VALUES
    (1,  '2026-12-11 07:00:00', 400, '2026-12-09 06:00:00', 1,  1,  'scheduled'),
    (2,  '2026-12-11 10:30:00', 450, '2026-12-09 06:05:00', 4,  3,  'scheduled'),
    (3,  '2026-12-11 14:00:00', 350, '2026-12-09 06:10:00', 2,  5,  'scheduled'),
    (4,  '2026-12-11 17:30:00', 300, '2026-12-09 06:15:00', 10, 7,  'scheduled'),
    (5,  '2026-12-12 08:00:00', 500, '2026-12-09 06:20:00', 5,  9,  'scheduled'),
    (6,  '2026-12-12 11:00:00', 550, '2026-12-09 06:25:00', 3,  11, 'scheduled'),
    (7,  '2026-12-12 14:30:00', 400, '2026-12-09 06:30:00', 11, 13, 'scheduled'),
    (8,  '2026-12-12 08:30:00', 250, '2026-12-09 06:35:00', 14, 14, 'scheduled'),
    (9,  '2026-12-12 17:00:00', 450, '2026-12-09 06:40:00', 16, 16, 'scheduled'),
    (10, '2026-12-13 07:30:00', 400, '2026-12-09 06:45:00', 1,  2,  'scheduled'),
    (11, '2026-12-13 10:00:00', 500, '2026-12-09 06:50:00', 6,  17, 'scheduled'),
    (12, '2026-12-13 13:30:00', 350, '2026-12-09 06:55:00', 2,  18, 'scheduled'),
    (13, '2026-12-13 16:00:00', 450, '2026-12-09 07:00:00', 4,  10, 'scheduled'),
    (14, '2026-12-13 18:30:00', 400, '2026-12-09 07:05:00', 3,  6,  'scheduled'),
    (15, '2026-12-14 09:00:00', 350, '2026-12-09 07:10:00', 5,  8,  'scheduled'),
    (16, '2026-12-14 12:30:00', 300, '2026-12-09 07:15:00', 10, 12, 'scheduled'),
    (17, '2026-12-14 15:00:00', 400, '2026-12-09 07:20:00', 11, 4,  'scheduled'),
    (18, '2026-12-15 08:30:00', 400, '2026-12-09 07:25:00', 1,  1,  'scheduled'),
    (19, '2026-12-15 11:30:00', 300, '2026-12-09 07:30:00', 14, 9,  'scheduled'),
    (20, '2026-12-15 14:00:00', 450, '2026-12-09 07:35:00', 16, 16, 'cancelled');

-- =====================================================================
-- 14. Профили зрителей. Бонусные баллы начисляются триггером
--     trg_ticket_bonus при каждой продаже билета.
-- =====================================================================

INSERT INTO planner_customerprofile (id, phone, bonus_points, user_id) VALUES
    (1,  '+7 900 200-00-01',  0, 1),
    (2,  '+7 900 200-00-02',  0, 2),
    (3,  '+7 900 200-00-03', 40, 3),
    (4,  '+7 900 200-00-04', 25, 4),
    (5,  '+7 900 200-00-05', 60, 5),
    (6,  '+7 900 200-00-06', 15, 6),
    (7,  '+7 900 200-00-07', 80, 7),
    (8,  '+7 900 200-00-08', 30, 8),
    (9,  '+7 900 200-00-09', 45, 9),
    (10, '+7 900 200-00-10', 10, 10),
    (11, '+7 900 200-00-11', 55, 11),
    (12, '+7 900 200-00-12', 20, 12),
    (13, '+7 900 200-00-13', 70, 13),
    (14, '+7 900 200-00-14', 35, 14),
    (15, '+7 900 200-00-15',  5, 15),
    (16, '+7 900 200-00-16', 90, 16);

-- =====================================================================
-- 15. Бронирования. Отменённые брони не имеют билетов.
-- =====================================================================

INSERT INTO planner_booking (id, created_at, user_id, session_id, status) VALUES
    (1,  '2026-12-09 09:00:00', 3,  1,  'confirmed'),
    (2,  '2026-12-09 09:05:00', 4,  1,  'confirmed'),
    (3,  '2026-12-09 09:10:00', 5,  2,  'confirmed'),
    (4,  '2026-12-09 09:15:00', 6,  2,  'pending'),
    (5,  '2026-12-09 09:20:00', 7,  3,  'confirmed'),
    (6,  '2026-12-09 09:25:00', 8,  3,  'confirmed'),
    (7,  '2026-12-09 09:30:00', 9,  4,  'confirmed'),
    (8,  '2026-12-09 09:35:00', 10, 5,  'confirmed'),
    (9,  '2026-12-09 09:40:00', 11, 6,  'confirmed'),
    (10, '2026-12-09 09:45:00', 12, 7,  'pending'),
    (11, '2026-12-09 09:50:00', 13, 8,  'confirmed'),
    (12, '2026-12-09 09:55:00', 14, 9,  'confirmed'),
    (13, '2026-12-09 10:00:00', 15, 10, 'confirmed'),
    (14, '2026-12-09 10:05:00', 16, 11, 'confirmed'),
    (15, '2026-12-09 10:10:00', 3,  12, 'confirmed'),
    (16, '2026-12-09 10:15:00', 4,  12, 'pending'),
    (17, '2026-12-09 10:20:00', 5,  13, 'cancelled'),
    (18, '2026-12-09 10:25:00', 6,  14, 'cancelled'),
    (19, '2026-12-09 10:30:00', 7,  15, 'cancelled'),
    (20, '2026-12-09 10:35:00', 8,  16, 'cancelled');

-- =====================================================================
-- 16. Билеты. Каждый билет проверяется триггерами: сеанс совпадает
--     с бронью, место существует в зале, место не продано повторно.
--     Триггеры также начисляют бонусы и пишут журнал продаж.
-- =====================================================================

INSERT INTO planner_ticket
    (id, row, seat_number, price, created_at, booking_id, session_id)
VALUES
    (1,  2, 3, 400, '2026-12-09 09:02:00', 1,  1),
    (2,  2, 4, 400, '2026-12-09 09:07:00', 2,  1),
    (3,  3, 5, 450, '2026-12-09 09:12:00', 3,  2),
    (4,  3, 6, 450, '2026-12-09 09:17:00', 4,  2),
    (5,  4, 7, 350, '2026-12-09 09:22:00', 5,  3),
    (6,  4, 8, 350, '2026-12-09 09:27:00', 6,  3),
    (7,  5, 2, 300, '2026-12-09 09:32:00', 7,  4),
    (8,  2, 8, 500, '2026-12-09 09:37:00', 8,  5),
    (9,  3, 4, 550, '2026-12-09 09:42:00', 9,  6),
    (10, 6, 3, 400, '2026-12-09 09:47:00', 10, 7),
    (11, 4, 6, 250, '2026-12-09 09:52:00', 11, 8),
    (12, 5, 5, 450, '2026-12-09 09:57:00', 12, 9),
    (13, 2, 2, 400, '2026-12-09 10:02:00', 13, 10),
    (14, 3, 3, 500, '2026-12-09 10:07:00', 14, 11),
    (15, 4, 8, 350, '2026-12-09 10:12:00', 15, 12),
    (16, 4, 9, 350, '2026-12-09 10:17:00', 16, 12);

-- =====================================================================
-- 17. Отзывы.
-- =====================================================================

INSERT INTO planner_review (id, text, created_at, author_id, movie_id) VALUES
    (1,  'Сильная история о людях, которые оказались вдали от дома.', '2026-12-01 09:00:00', 3,  1),
    (2,  'Шутки точные, второй раз смеялся так же громко.', '2026-12-01 09:10:00', 4,  2),
    (3,  'Океан снят прекрасно, но финал слишком быстрый.', '2026-12-05 10:00:00', 5,  3),
    (4,  'Атмосфера города впечатляет, сюжет держит до последней минуты.', '2026-12-06 11:00:00', 6,  4),
    (5,  'Крепкий боевик с хорошей командой на экране.', '2026-12-02 12:00:00', 7,  5),
    (6,  'Жду премьеру, трейлер обещает большой масштаб.', '2026-12-07 13:00:00', 8,  6),
    (7,  'Тёплый семейный фильм, пересматриваем каждый год.', '2026-11-20 14:00:00', 9,  7),
    (8,  'Приключение для всей семьи, детям понравилось.', '2026-11-21 15:00:00', 10, 8),
    (9,  'Классическая комедия, которая не стареет.', '2026-11-22 16:00:00', 11, 9),
    (10, 'Смотрели с детьми, обсуждали механический театр весь вечер.', '2026-12-03 17:00:00', 12, 10),
    (11, 'Репортёрская тема раскрыта честно, напряжение не отпускает.', '2026-12-04 18:00:00', 13, 11),
    (12, 'Красивая история о городе и о любви к своему делу.', '2026-12-08 09:30:00', 14, 1),
    (13, 'Звёздный мост снят с размахом, спецэффекты на уровне.', '2026-12-08 10:30:00', 15, 6),
    (14, 'Анимация добрая, звёзды нарисованы волшебно.', '2026-12-02 11:30:00', 16, 14),
    (15, 'Документальная часть про Марс очень познавательная.', '2026-12-08 12:30:00', 1,  18),
    (16, 'Исторические детали радуют, но два с половиной часа тяжело.', '2026-12-08 13:30:00', 2,  13);

-- =====================================================================
-- 18. Журнал миграций. Django должен видеть, что схема уже развёрнута.
-- =====================================================================

INSERT INTO django_migrations (id, app, name, applied) VALUES
    (1,  'contenttypes', '0001_initial', '2026-12-09 05:40:00'),
    (2,  'auth', '0001_initial', '2026-12-09 05:40:10'),
    (3,  'admin', '0001_initial', '2026-12-09 05:40:20'),
    (4,  'admin', '0002_logentry_remove_auto_add', '2026-12-09 05:40:30'),
    (5,  'admin', '0003_logentry_add_action_flag_choices', '2026-12-09 05:40:40'),
    (6,  'contenttypes', '0002_remove_content_type_name', '2026-12-09 05:40:50'),
    (7,  'auth', '0002_alter_permission_name_max_length', '2026-12-09 05:41:00'),
    (8,  'auth', '0003_alter_user_email_max_length', '2026-12-09 05:41:10'),
    (9,  'auth', '0004_alter_user_username_opts', '2026-12-09 05:41:20'),
    (10, 'auth', '0005_alter_user_last_login_null', '2026-12-09 05:41:30'),
    (11, 'auth', '0006_require_contenttypes_0002', '2026-12-09 05:41:40'),
    (12, 'auth', '0007_alter_validators_add_error_messages', '2026-12-09 05:41:50'),
    (13, 'auth', '0008_alter_user_username_max_length', '2026-12-09 05:42:00'),
    (14, 'auth', '0009_alter_user_last_name_max_length', '2026-12-09 05:42:10'),
    (15, 'auth', '0010_alter_group_name_max_length', '2026-12-09 05:42:20'),
    (16, 'auth', '0011_update_proxy_permissions', '2026-12-09 05:42:30'),
    (17, 'auth', '0012_alter_user_first_name_max_length', '2026-12-09 05:42:40'),
    (18, 'planner', '0001_initial', '2026-12-09 05:43:00'),
    (19, 'sessions', '0001_initial', '2026-12-09 05:43:10'),
    (20, 'planner', '0002_cinema_alter_movie_duration_cinemasession_booking_and_more', '2026-12-09 05:43:20'),
    (21, 'planner', '0003_customerprofile', '2026-12-09 05:43:30'),
    (22, 'planner', '0004_views_and_triggers', '2026-12-09 05:43:40'),
    (23, 'planner', '0005_alter_genre_options_alter_movie_options_and_more', '2026-12-09 05:43:50'),
    (24, 'planner', '0006_postgres_cascade_rules', '2026-12-09 05:44:00'),
    (25, 'planner', '0007_normalization_statuses_indexes', '2026-12-09 05:44:10'),
    (26, 'planner', '0008_ticket_session_guards', '2026-12-09 05:44:20'),
    (27, 'planner', '0009_auditlog', '2026-12-09 05:44:30');

COMMIT;

PRAGMA foreign_keys = ON;

-- =====================================================================
-- 19. Проверочные запросы. Выполнять после развёртывания вручную.
-- =====================================================================

-- Целостность ссылок: запрос должен вернуть пустой результат.
-- PRAGMA foreign_key_check;

-- Целостность файла базы.
-- PRAGMA integrity_check;

-- Количество строк в основных таблицах.
-- SELECT 'auth_user' AS table_name, COUNT(*) AS rows_count FROM auth_user
-- UNION ALL SELECT 'planner_movie', COUNT(*) FROM planner_movie
-- UNION ALL SELECT 'planner_cinema', COUNT(*) FROM planner_cinema
-- UNION ALL SELECT 'planner_hall', COUNT(*) FROM planner_hall
-- UNION ALL SELECT 'planner_cinemasession', COUNT(*) FROM planner_cinemasession
-- UNION ALL SELECT 'planner_booking', COUNT(*) FROM planner_booking
-- UNION ALL SELECT 'planner_ticket', COUNT(*) FROM planner_ticket
-- UNION ALL SELECT 'planner_review', COUNT(*) FROM planner_review
-- UNION ALL SELECT 'planner_customerprofile', COUNT(*) FROM planner_customerprofile
-- UNION ALL SELECT 'audit_log', COUNT(*) FROM audit_log;

-- Сводка по фильмам.
-- SELECT movie_title, tickets_count, revenue
-- FROM view_movie_stats ORDER BY revenue DESC;

-- Расписание сеансов.
-- SELECT starts_at, movie_title, cinema_name, hall_name, price, status_name
-- FROM view_session_schedule ORDER BY starts_at;

-- Журнал продаж, заполненный триггером.
-- SELECT id, movie_title, seat_label, amount, created_at
-- FROM audit_log ORDER BY id;
