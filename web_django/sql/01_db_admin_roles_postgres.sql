-- ============================================================================
--  Роли и права на уровне СУБД PostgreSQL 17
--  Проект «Кинотеатр» (web_django)
--
--  Скрипт выполняется суперпользователем postgres один раз после создания БД:
--      psql -U postgres -d cinema -f sql/01_db_admin_roles_postgres.sql
--
--  Пароли заменяются при развёртывании. В репозиторий реальные пароли
--  не попадают: они задаются в .env (DB_PASSWORD) и в менеджере секретов.
-- ============================================================================

-- 1. Роли кластера -----------------------------------------------------------
-- Владелец БД: администратор с полными правами на объекты проекта,
-- но без SUPERUSER (принцип наименьших привилегий).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cinema_dba') THEN
        CREATE ROLE cinema_dba LOGIN PASSWORD 'ChangeMe_DBA_2026'
            NOSUPERUSER CREATEDB CREATEROLE NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cinema_app') THEN
        CREATE ROLE cinema_app LOGIN PASSWORD 'ChangeMe_App_2026'
            NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cinema_readonly') THEN
        CREATE ROLE cinema_readonly LOGIN PASSWORD 'ChangeMe_Read_2026'
            NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT;
    END IF;
END
$$;

-- 2. Владелец базы и схемы --------------------------------------------------
ALTER DATABASE cinema OWNER TO cinema_dba;
ALTER SCHEMA public OWNER TO cinema_dba;

-- 3. Закрываем доступ по умолчанию ------------------------------------------
REVOKE ALL ON DATABASE cinema FROM PUBLIC;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;

GRANT CONNECT, TEMPORARY ON DATABASE cinema TO cinema_dba;
GRANT CONNECT ON DATABASE cinema TO cinema_app, cinema_readonly;

GRANT USAGE, CREATE ON SCHEMA public TO cinema_dba;
GRANT USAGE ON SCHEMA public TO cinema_app, cinema_readonly;

-- 4. Администратор БД: полные права на схему и данные -----------------------
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO cinema_dba;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO cinema_dba;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO cinema_dba;

-- 5. Пользователь приложения: только чтение и запись данных -----------------
--    DDL (CREATE/ALTER/DROP), TRUNCATE и управление правами запрещены.
GRANT SELECT, INSERT, UPDATE, DELETE
    ON ALL TABLES IN SCHEMA public TO cinema_app;
GRANT USAGE, SELECT
    ON ALL SEQUENCES IN SCHEMA public TO cinema_app;

-- 6. Аналитик / гость: только чтение ---------------------------------------
GRANT SELECT ON ALL TABLES IN SCHEMA public TO cinema_readonly;

-- 7. Права на будущие таблицы (создаются миграциями от cinema_dba) ----------
ALTER DEFAULT PRIVILEGES FOR ROLE cinema_dba IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO cinema_app;
ALTER DEFAULT PRIVILEGES FOR ROLE cinema_dba IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO cinema_app;
ALTER DEFAULT PRIVILEGES FOR ROLE cinema_dba IN SCHEMA public
    GRANT SELECT ON TABLES TO cinema_readonly;

-- 8. Комментарии для сопровождения ------------------------------------------
COMMENT ON ROLE cinema_dba IS 'DBA: владелец БД cinema, полные права на объекты';
COMMENT ON ROLE cinema_app IS 'Приложение: SELECT/INSERT/UPDATE/DELETE, без DDL';
COMMENT ON ROLE cinema_readonly IS 'Аналитика и отчёты: только SELECT';
