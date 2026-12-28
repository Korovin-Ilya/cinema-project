# Сборка и запуск

## Django (сервер и сайт)

Разработка:

```powershell
cd web_django
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py runserver
```

Для быстрого развёртывания демонстрационной базы без прохода всех миграций предназначен скрипт `sql/deploy_database.sql`. Он создаёт схему, представления, триггеры и наполняет таблицы согласованными данными:

```powershell
cd web_django
.\venv\Scripts\python.exe -c "import sqlite3, pathlib; c = sqlite3.connect('cinema_deploy.sqlite3'); c.executescript(pathlib.Path('sql/deploy_database.sql').read_text(encoding='utf-8')); c.close()"
$env:DB_NAME = (Resolve-Path 'cinema_deploy.sqlite3')
.\venv\Scripts\python.exe manage.py runserver
```

Скрипт рассчитан на новую пустую базу SQLite. Подробности и проверка описаны в `doc/sysadmin.md`, раздел 3.7.

Для продакшена в `.env` выставить `DJANGO_DEBUG=false` и конкретные хосты в `DJANGO_ALLOWED_HOSTS`, затем:

```powershell
.\venv\Scripts\python.exe manage.py collectstatic --noinput
.\venv\Scripts\python.exe manage.py check --deploy
```

Секретный ключ задаётся только в `.env` (`DJANGO_SECRET_KEY`). Никогда не коммитьте `.env` и `db.sqlite3`. Для PostgreSQL укажите в `.env` `DB_ENGINE=postgresql` и параметры `DB_NAME`/`DB_USER`/`DB_PASSWORD`/`DB_HOST`/`DB_PORT`.

## Android APK

```powershell
cd mobile_android
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
.\gradlew.bat assembleDebug
```

Готовый файл: `mobile_android/app/build/outputs/apk/debug/app-debug.apk`.

Для эмулятора адрес сервера — `http://10.0.2.2:8000/`; для реального устройства замените его в «Профиль» → «Адрес API» на IP компьютера в локальной сети, например `http://192.168.1.10:8000/`. В манифесте разрешён cleartext HTTP.

Релизная сборка (при наличии подписи): `.\gradlew.bat assembleRelease`.

## Desktop EXE / single-file publish

```powershell
cd desktop_csharp\TaskManagerDesktop
dotnet publish -c Release -r win-x64 --self-contained false /p:PublishSingleFile=true
```

Результат: `bin\Release\net8.0-windows\win-x64\publish\TaskManagerDesktop.exe`. Рядом должен лежать `appsettings.json` (он копируется проектом); переменная `CINEMA_API_URL` имеет приоритет над файлом.

Для полностью автономного запуска добавьте `--self-contained true`.

## Чек-лист перед защитой

- [ ] Django запущен на порту 8000, суперпользователь создан.
- [ ] `manage.py check`, `makemigrations --check --dry-run`, `manage.py test` — без ошибок.
- [ ] Android `assembleDebug` и `test` — без ошибок; APK скопирован в `doc/screenshots/` или приложен отдельно.
- [ ] Desktop `dotnet build` и publish — без ошибок; EXE приложен отдельно.
- [ ] Сделаны скриншоты по списку в `doc/screenshots/README.md`.
- [ ] `.env` и `db.sqlite3` не попали в архив/репозиторий.
