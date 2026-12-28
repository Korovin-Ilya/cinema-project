# Архитектура

## Общая схема

```mermaid
flowchart LR
    subgraph Clients
      Web[Сайт Django]
      Android[Android-приложение]
      Desktop[WinForms-панель]
    end
    Web --> Django[Django + DRF API]
    Android -->|Retrofit / JWT| Django
    Desktop -->|HttpClient / JWT| Django
    Django --> DB[(SQLite: db.sqlite3)]
    Django --> Admin[Django Admin]
```

Единственный источник данных — `web_django/db.sqlite3`. Клиенты не обращаются к базе напрямую: весь доступ идёт через REST API. Сайт дополнительно использует обычные Django-представления и шаблоны.

## Слои Django

- `core/` — настройки, URLs, DRF-конфигурация, загрузка `.env`.
- `planner/models.py` — модели: `Movie`, `Genre`, `Tag`, `Review`, `Cinema`, `Hall`, `CinemaSession`, `Booking`, `Ticket`, `CustomerProfile` (связь 1:1 с пользователем).
- `planner/serializers.py` — валидация и JSON-представление; здесь же проверяются занятые места, конфликт сеансов, архивные фильмы и неактивные залы, а цена билета принудительно берётся из сеанса.
- `planner/filters.py` — фильтры `filter_movies()` / `filter_sessions()`, используемые и API, и сайтом.
- `planner/views.py` — viewsets API, JWT-авторизация, админские эндпоинты и HTML-страницы.
- `planner/permissions.py` — `IsAdminOrReadOnly`, `IsOwnerOrAdmin`.
- `planner/templates/planner/` — каталог, карточка фильма и расписание.

## Потоки данных клиентов

### Android

`ApiClient` (Retrofit + interceptor с JWT + OkHttp `Authenticator`) → `Repository` → fragment'ы. При ответе `401` `Authenticator` синхронно обновляет access через `/api/token/refresh/` и повторяет исходный запрос; при отказе refresh токены очищаются и открывается экран входа. При сетевой ошибке `Repository` читает кэш из `DatabaseHelper` (SQLite) и показывает пометку «офлайн». Локальная БД содержит 4 таблицы (`movies`, `sessions`, `pending_movies`, `pending_bookings`); все операции с ней идут через фоновый `ExecutorService`, сетевые вызовы — через `enqueue()`. В офлайн-очередь попадают только сетевые ошибки (`IOException`), а не ответы `4xx/5xx`. Отложенные фильмы и бронирования отправляются при восстановлении сети (`ConnectivityManager.NetworkCallback`) или кнопкой «Синхронизировать» в профиле; `pending_bookings.server_booking_id` не даёт повторно создать уже существующую бронь. Экран деталей умеет перезапрашивать статус фильма (IT-03), сообщения показываются через Material Snackbar.

### Desktop

`LoginForm` получает JWT через `/api/token/` и дополнительно проверяет доступ к `/api/stats/`, отсекая не-staff пользователей. `ApiClient` добавляет заголовок `Authorization: Bearer ...`, при `401` обновляет access через `/api/token/refresh/` (с единым `SemaphoreSlim`, чтобы параллельные запросы не делали лишних обновлений) и повторяет исходный запрос. Методы `Get/Post/Put/Patch/Delete` асинхронные и используют общий обработчик сетевых ошибок. `Form1` отображает 8 вкладок с `DataGridView`, привязанными к `ObservableCollection<T>`, формы редактирования с `DateTimePicker`/`ComboBox`, поиск по строкам, смену статуса фильма через PATCH и экспорт в Excel (ClosedXML). Вкладка «Аналитика» дополнительно показывает сводную таблицу по кинотеатрам из `/api/stats/cinemas/` (сеансы, билеты, выручка, средний чек).

## Роли и права

| Действие | Гость | Пользователь | Сотрудник (staff) |
| --- | --- | --- | --- |
| Чтение фильмов, сеансов, кинотеатров | да | да | да |
| Создание фильма/отзыва | нет | да | да |
| Создание кинотеатра/зала/сеанса | нет | нет | да |
| Список пользователей и статистика | нет | нет | да |
| Свои бронирования/билеты | нет | да | да |
| Чужие бронирования/билеты | нет | нет | да |

Поля `author` у фильмов/отзывов, `user` у бронирований и `price` у билета сервер выставляет сам; подменить их через JSON нельзя. Правила доступа закреплены в `planner/permissions.py` и `planner/views.py`, а матрица прав и развёрнутые сценарии по ролям приведены в таблице выше и в `doc/testing.md`.
