# Кинотеатр — три приложения с общей базой Django

**ФИО студентов-разработчиков:** Коровин Илья.

Учебный проект: единое хранилище данных на Django + REST API, веб-сайт, Android-клиент и WinForms-панель администратора. Все клиенты работают с одной базой через HTTP API.

**Репозиторий:** https://github.com/Korovin-Ilya/cinema-project  
**Канбан-доска:** https://github.com/users/Korovin-Ilya/projects/2  
**Релиз с APK и EXE:** https://github.com/Korovin-Ilya/cinema-project/releases/tag/v1.0.0

## Архитектура взаимодействия

```mermaid
flowchart LR
    Web[Сайт Django] --> API
    Android[Android-клиент<br/>Retrofit + JWT + SQLite] --> API
    Desktop[WinForms-панель<br/>HttpClient + JWT] --> API
    API[Django REST API] --> DB[(SQLite / PostgreSQL)]
    API --> Admin[Django Admin]
```

Подробности — в [документации].

> Папки называются `TaskManager*`, но предметная область — кинотеатр: фильмы, сеансы, кинотеатры, залы, бронирования и билеты.

## Состав

| Каталог | Что это | Технологии |
| --- | --- | --- |
| `web_django/` | Центральная база, DRF API, сайт и Django Admin | Django 6.1, DRF, SimpleJWT, SQLite |
| `mobile_android/` | Мобильный клиент для зрителя | Java, Retrofit, OkHttp, SQLite, Material 3 |
| `desktop_csharp/` | Панель администратора | .NET 8, WinForms, HttpClient, System.Text.Json |

## Быстрый старт

### 1. Запустить центр данных

```powershell
cd web_django
copy .env.example .env        # при первом запуске; затем при необходимости поменять ключ
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py runserver
```

Сайт: `http://127.0.0.1:8000/` · Admin: `http://127.0.0.1:8000/admin/` · API: `http://127.0.0.1:8000/api/`

Для чистой базы с готовым набором данных предназначен скрипт `web_django/sql/deploy_database.sql`. Он создаёт 25 таблиц, представления, триггеры и наполняет основные таблицы; порядок запуска описан в `doc/sysadmin.md`, раздел 3.7.

### 2. Подключить клиентов

- **Android**: запустить эмулятор, собрать `app-debug.apk` (см. `doc/deployment.md`). Базовый адрес по умолчанию — `http://10.0.2.2:8000/`; его можно изменить в разделе «Профиль». Требуется включённый Django-сервер на порту 8000.
- **Desktop**: `dotnet run` из `desktop_csharp/TaskManagerDesktop`. При входе использовать логин/пароль суперпользователя (staff). Адрес API берётся из переменной `CINEMA_API_URL` (приоритет) или `appsettings.json`. Готовый EXE: `desktop_csharp/TaskManagerDesktop/bin/Release/net8.0-windows/win-x64/publish/TaskManagerDesktop.exe`.

## Галерея скриншотов

Реальные снимки лежат в `doc/screenshots/`; полный перечень обязательных кадров и отметки о готовности — в [чек-листе](doc/screenshots/README.md).

### Веб-портал (адаптивная вёрстка)

![Каталог фильмов, десктоп](doc/screenshots/01-web-catalog.png)
![Каталог с фильтром «В прокате»](doc/screenshots/02-web-filters.png)
![Детальная страница фильма](doc/screenshots/03-web-detail.png)
![Каталог фильмов, мобильная ширина](doc/screenshots/02-web-mobile.png)
![Расписание сеансов, десктоп](doc/screenshots/04-web-schedule.png)
![Расписание сеансов, мобильная ширина](doc/screenshots/05-web-mobile-schedule.png)
![Django Admin: список фильмов](doc/screenshots/05-django-admin.png)
![Ответ Django REST Framework на /api/movies/](doc/screenshots/16-api-swagger-or-response.png)

### Android-клиент (светлая тема)

| Вход | Афиша | Профиль | Сеансы | Бронирование |
| --- | --- | --- | --- | --- |
| ![Вход](doc/screenshots/06-android-login.png) | ![Афиша](doc/screenshots/07-android-catalog.png) | ![Профиль](doc/screenshots/11-android-profile.png) | ![Сеансы](doc/screenshots/09-android-sessions.png) | ![Бронирование](doc/screenshots/10-android-booking.png) |

Кадры тёмной темы Android, деталей фильма и обновления статуса после Desktop (`08`, `17`, `18`) пока не сняты — см. [чек-лист](doc/screenshots/README.md).

### Десктопная админка (WinForms)

![Окно входа](doc/screenshots/12-desktop-login.png)
![Вкладка «Фильмы»: статус и сохранение](doc/screenshots/19-desktop-status-change.png)
![Вкладка «Сеансы»](doc/screenshots/14-desktop-sessions.png)
![Вкладка «Аналитика»](doc/screenshots/15-desktop-analytics.png)
![Диалог редактирования](doc/screenshots/20-desktop-edit-dialog.png)


## Проверка

```powershell
# Django (17 автотестов)
cd web_django
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test

# Android
cd mobile_android
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
.\gradlew.bat assembleDebug
.\gradlew.bat test

# Desktop
cd desktop_csharp\TaskManagerDesktop
dotnet build
```

## Документация

- [Соответствие требованиям](doc/compliance.md)
- [Раздел 1. Функциональные требования](doc/requirements.md)
- [Раздел 2. Руководство пользователя](doc/user_guide.md)
- [Раздел 3. Руководство системного администратора](doc/sysadmin.md)
- [Архитектура](doc/architecture.md)
- [REST API](doc/api.md)
- [Тестовые сценарии IT-01–IT-05, TC-W01](doc/testing.md)
- [Сборка и запуск APK/EXE](doc/deployment.md)
- [Чек-лист скриншотов](doc/screenshots/README.md)

## Безопасность

Секретный ключ Django вынесен в `web_django/.env` (переменная `DJANGO_SECRET_KEY`) и не хранится в `settings.py`. Файл `.env` и база `db.sqlite3` игнорируются Git. Пароли пользователей хранятся в хешированном виде. Клиенты получают JWT access (30 минут) и refresh (7 дней) и автоматически обновляют access через `/api/token/refresh/` при ответе `401`. Сервер всегда сам подставляет `author`/`user` из токена, а цену билета — из выбранного сеанса (переданная клиентом цена игнорируется).
