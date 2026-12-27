-- ============================================================================
--  Проверка ограничений, каскадов и прав ролей
--  Запуск: psql -U postgres -d cinema -f sql/db_admin_tests.sql
--  Все изменения данных откатываются, демо-база остаётся неизменной.
-- ============================================================================
\set ON_ERROR_STOP off
\pset pager off

\echo '=== 1. cinema_readonly: чтение разрешено ==='
SET ROLE cinema_readonly;
SELECT count(*) AS movies_visible FROM planner_movie;

\echo '=== 2. cinema_readonly: запись запрещена ==='
INSERT INTO planner_movie (title, status, duration, author_id)
VALUES ('Запись readonly', 'soon', 90, (SELECT id FROM auth_user ORDER BY id LIMIT 1));

\echo '=== 3. cinema_app: чтение разрешено ==='
RESET ROLE;
SET ROLE cinema_app;
SELECT count(*) AS movies_visible FROM planner_movie;

\echo '=== 4. cinema_app: запись разрешена (откат) ==='
BEGIN;
INSERT INTO planner_movie (title, status, duration, author_id)
VALUES ('Тестовый фильм (app)', 'soon', 95, (SELECT id FROM auth_user ORDER BY id LIMIT 1));
ROLLBACK;

\echo '=== 5. cinema_app: DDL запрещён ==='
CREATE TABLE app_should_fail (id integer);

\echo '=== 6. CHECK: длительность должна быть >= 1 ==='
INSERT INTO planner_movie (title, status, duration, author_id)
VALUES ('Нулевая длительность', 'soon', 0, (SELECT id FROM auth_user ORDER BY id LIMIT 1));

\echo '=== 7. CHECK: статус должен быть из списка ==='
INSERT INTO planner_movie (title, status, duration, author_id)
VALUES ('Неизвестный статус', 'wrong', 90, (SELECT id FROM auth_user ORDER BY id LIMIT 1));

\echo '=== 8. UNIQUE: место нельзя продать дважды ==='
INSERT INTO planner_ticket (booking_id, session_id, row, seat_number, price, created_at)
SELECT booking_id, session_id, row, seat_number, price, created_at
FROM planner_ticket ORDER BY id LIMIT 1;

\echo '=== 9. RESTRICT: фильм с сеансами удалить нельзя ==='
DELETE FROM planner_movie
WHERE id = (SELECT movie_id FROM planner_cinemasession ORDER BY id LIMIT 1);

\echo '=== 10. SET NULL: удаление жанра обнуляет movie.genre_id ==='
BEGIN;
SELECT count(*) AS movies_without_genre_before FROM planner_movie WHERE genre_id IS NULL;
DELETE FROM planner_genre
WHERE id = (SELECT genre_id FROM planner_movie WHERE genre_id IS NOT NULL ORDER BY id LIMIT 1);
SELECT count(*) AS movies_without_genre_after FROM planner_movie WHERE genre_id IS NULL;
ROLLBACK;

\echo '=== 11. CASCADE: удаление брони удаляет её билеты ==='
BEGIN;
SELECT count(*) AS tickets_before FROM planner_ticket;
DELETE FROM planner_booking
WHERE id = (SELECT booking_id FROM planner_ticket ORDER BY id LIMIT 1);
SELECT count(*) AS tickets_after FROM planner_ticket;
ROLLBACK;

\echo '=== 12. RESTRICT: пользователя с фильмами удалить нельзя ==='
DELETE FROM auth_user
WHERE id = (SELECT author_id FROM planner_movie ORDER BY id LIMIT 1);

RESET ROLE;
\echo '=== Проверка завершена: все изменения откатаны ==='
