-- Индексы частого поиска для PostgreSQL и SQLite.
-- Выполнять после миграции 0007 или на схеме, где уже созданы
-- справочники статусов. Синтаксис совместим с обеими СУБД.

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
