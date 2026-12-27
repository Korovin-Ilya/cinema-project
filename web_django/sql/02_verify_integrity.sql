-- ============================================================================
--  Проверка ограничений, связей и прав (PostgreSQL 17)
--  psql -U postgres -d cinema -f sql/02_verify_integrity.sql
-- ============================================================================

\echo '=== 1. Роли кластера ==='
SELECT rolname AS role,
       rolsuper AS superuser,
       rolcanlogin AS can_login,
       rolcreatedb AS create_db,
       rolcreaterole AS create_role
FROM pg_roles
WHERE rolname LIKE 'cinema_%'
ORDER BY rolname;

\echo '=== 2. Права на таблицу planner_movie ==='
SELECT grantee, privilege_type
FROM information_schema.role_table_grants
WHERE table_schema = 'public' AND table_name = 'planner_movie'
ORDER BY grantee, privilege_type;

\echo '=== 3. Внешние ключи и правила ON DELETE / ON UPDATE ==='
SELECT conrelid::regclass AS table_name,
       conname AS constraint_name,
       confrelid::regclass AS referenced_table,
       CASE confdeltype
           WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT'
           WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL'
           WHEN 'd' THEN 'SET DEFAULT' END AS on_delete,
       CASE confupdtype
           WHEN 'a' THEN 'NO ACTION' WHEN 'r' THEN 'RESTRICT'
           WHEN 'c' THEN 'CASCADE' WHEN 'n' THEN 'SET NULL'
           WHEN 'd' THEN 'SET DEFAULT' END AS on_update
FROM pg_constraint
WHERE contype = 'f'
  AND connamespace = 'public'::regnamespace
ORDER BY table_name, constraint_name;

\echo '=== 4. CHECK- и UNIQUE-ограничения ==='
SELECT conrelid::regclass AS table_name,
       conname AS constraint_name,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace
  AND contype IN ('c', 'u')
ORDER BY table_name, constraint_name;

\echo '=== 5. Структура planner_movie ==='
\d+ planner_movie
