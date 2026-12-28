# Раздел 3. Руководство системного администратора (SysAdmin Guide)

## 3.1. Минимальные системные требования

| Компонент | Требования |
| --- | --- |
| Django | Windows 10/11 или Ubuntu 20.04+; Python 3.12+ (проверено на 3.14); SQLite (или PostgreSQL); 500 МБ на диске; порт 8000 |
| Android | Android 7.0+ (API 24+); RAM 2 ГБ; 50 МБ свободного места; доступ к `10.0.2.2:8000` (эмулятор) или IP сервера в LAN |
| Desktop | Windows 10/11; .NET 8 runtime (для single-file publish); RAM 4 ГБ; 100 МБ на диске |

## 3.2. Порядок развертывания бэкенда

```powershell
git clone <url репозитория>
cd project\web_django
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env        # заменить DJANGO_SECRET_KEY, выставить DEBUG/ALLOWED_HOSTS
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

Дополнительно: `python manage.py collectstatic --noinput` и `python manage.py check --deploy` перед публикацией. Для PostgreSQL задайте в `.env`: `DB_ENGINE=postgresql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (нужен драйвер `psycopg2-binary`/`psycopg`).

## 3.3. Пути хранения баз данных

- Сервер: `web_django/db.sqlite3` (создаётся миграциями, в репозиторий не попадает).
- Android: `/data/data/com.example.taskmanagermobile/databases/cinema.db`.
- Desktop: данных не хранит, работает только через API; настройки — `appsettings.json` рядом с EXE.

## 3.4. Роли СУБД и разграничение доступа (PostgreSQL)

SQLite не поддерживает учётные записи и роли, поэтому разграничение доступа выполняется на PostgreSQL. Скрипт `web_django/sql/01_db_admin_roles_postgres.sql` создаёт три роли и закрывает доступ `PUBLIC` к базе и схеме:

| Роль | Назначение | Права |
| --- | --- | --- |
| `cinema_dba` | Администратор БД, владелец схемы | DDL, SELECT/INSERT/UPDATE/DELETE, TRUNCATE, управление правами; без SUPERUSER |
| `cinema_app` | Рабочая учётная запись Django | SELECT/INSERT/UPDATE/DELETE, USAGE/SELECT последовательностей; без DDL |
| `cinema_readonly` | Отчёты и проверка данных | только SELECT |

Порядок настройки: развернуть БД от `cinema_dba`, применить скрипт под суперпользователем, затем указать в `.env` рабочую роль `DB_USER=cinema_app` (миграции выполнять от `cinema_dba`). Проверка прав — `web_django/sql/02_verify_integrity.sql` и `doc/sql/db_admin_tests.sql`, аудит прав — `python manage.py db_audit --tables`.

Регулярные операции администратора:

- резервная копия: `pg_dump -Fc -U cinema_dba cinema > cinema.dump`, восстановление `pg_restore -U cinema_dba -d cinema cinema.dump`;
- резервная копия SQLite: `python manage.py db_backup`, копии сохраняются в `web_django/backups`, команда сразу проверяет целостность и печатает SHA-256;
- восстановление SQLite: `python manage.py db_restore backups/<файл> --yes`, перед заменой базы создаётся страховочная копия текущего состояния;
- проверка регламента восстановления: `python manage.py db_simulate_failure --table planner_ticket --yes` удаляет таблицу, применять только на тестовой копии базы;
- аудит схемы и осиротевших строк: `python manage.py db_audit --tables` (для PostgreSQL задать `DB_ENGINE=postgresql` и параметры подключения);
- контроль изменений схемы: `python manage.py makemigrations --check --dry-run` перед выкладкой;
- проверка ограничений и каскадов: `doc/sql/db_admin_tests.sql` (все изменения откатываются).

## 3.5. Нормализация и индексы

Статусы фильмов, сеансов и бронирований вынесены в справочники `planner_moviestatus`, `planner_sessionstatus` и `planner_bookingstatus`. Поля `status` в основных таблицах ссылаются на код справочника; REST API по-прежнему принимает и возвращает строковые коды через `SlugRelatedField`, поэтому клиенты не требуют изменений.

- Индексы: `movie_title_idx`, `movie_status_title_idx`, `movie_premiere_idx`, `session_starts_idx`, `session_movie_start_idx`, `booking_status_created_idx`, `booking_user_created_idx`; внешние ключи индексируются Django автоматически.
- Триггеры `trg_ticket_booking_session_guard`, `trg_ticket_booking_session_update_guard` и `trg_booking_session_guard` не дают билету и брони разойтись по сеансу.
- Готовые SQL-скрипты: `web_django/sql/03_normalization_indexes.sql`, `04_normalization_statuses_postgres.sql`, `05_normalization_statuses_sqlite.sql`.
- Проверка: `python manage.py makemigrations --check --dry-run`, `python manage.py test`, затем `PRAGMA foreign_key_check` и `EXPLAIN QUERY PLAN` для поиска по названию и дате.

## 3.6. Представления, триггер и журнал событий

Для сводных отчётов созданы представления `view_movie_stats` и `view_session_schedule`, а для аудита продаж — таблица `audit_log` и триггер `trg_ticket_sale_audit`.

- `view_movie_stats` отдаёт название фильма, количество проданных билетов и выручку; фильмы без продаж остаются в отчёте с нулевыми значениями.
- `view_session_schedule` отдаёт расписание с фильмом, кинотеатром, залом, ценой, статусом, вместимостью и числом проданных мест.
- `trg_ticket_sale_audit` срабатывает после вставки билета и записывает событие `ticket_sale` в `audit_log`; журнал доступен в админке только для чтения.
- SQL-скрипты: `web_django/sql/06_views_and_audit_sqlite.sql`, `web_django/sql/07_views_and_audit_postgres.sql`; миграция — `planner/migrations/0009_auditlog.py`.
- Проверка: `python manage.py test`, запросы к представлениям, `SELECT * FROM audit_log`, `PRAGMA foreign_key_check`.

## 3.7. Развёртывание базы данных с нуля

Полный скрипт `web_django/sql/deploy_database.sql` создаёт служебные и прикладные таблицы, индексы, представления, триггеры и демонстрационные данные. Скрипт рассчитан на новую пустую базу SQLite; повторный запуск пересоздаёт схему. Порядок развёртывания:

```powershell
cd web_django
.\venv\Scripts\python.exe -c "import sqlite3, pathlib; c = sqlite3.connect('cinema_deploy.sqlite3'); c.executescript(pathlib.Path('sql/deploy_database.sql').read_text(encoding='utf-8')); c.close()"
$env:DB_NAME = (Resolve-Path 'cinema_deploy.sqlite3')
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

При наличии утилиты `sqlite3` допускается прямой запуск: `sqlite3 cinema_deploy.sqlite3 < sql/deploy_database.sql`. Скрипт отмечает миграции 0001–0009 как применённые, поэтому `manage.py migrate` на такой базе не вносит изменений. Проверка: `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, `manage.py check`, `makemigrations --check --dry-run`. Учётные записи: `admin/admin12345` и `manager/cinema123`; остальные пользователи используют пароль `cinema123`.

## 3.8. Типичные неисправности

| Симптом | Проверка |
| --- | --- |
| Клиенты не видят данные | Сервер должен слушать `0.0.0.0:8000`, брандмауэр должен пропускать порт; адрес в Android/Desktop должен совпадать с IP сервера |
| При перезапуске сервера разлогинивает всех | В `.env` не задан или изменился `DJANGO_SECRET_KEY` |
| Android показывает «офлайн» | Net доступен? Проверьте `ACCESS_NETWORK_STATE`, cleartext HTTP и адрес API в профиле |
| Android или Desktop просит войти заново | Access-токен живёт 30 минут и обновляется автоматически; refresh-токен — 7 дней. Если refresh истёк или изменился `DJANGO_SECRET_KEY`, выполните вход заново |
| Desktop пишет «Сервер временно недоступен» | Проверьте доступность `/api/stats/` и токен staff-пользователя |
