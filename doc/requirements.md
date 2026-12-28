# Раздел 1. Функциональные требования (Requirements Specification)

## 1.1. Назначение системы

Информационная система «Кинотеатр» автоматизирует работу кинотеатра: каталог фильмов, расписание сеансов, бронирование мест и продажу билетов. Система состоит из трёх компонентов:

1. **Web (Django)** — центральная реляционная база, REST API, сайт и админ-панель.
2. **Mobile (Android, Java)** — клиент зрителя: афиша, поиск, детали фильма, сеансы, бронирование, офлайн-кэш.
3. **Desktop (C#, WinForms)** — панель администратора: CRUD всех справочников, фильтрация, аналитика, экспорт отчётов.

Предметная область выбрана из **Блока 3 «Сфера услуг»** (объекты/сеансы, бронирования, отзывы) с элементами Блока 5 (учёт, аналитика, логирование через Django Admin).

## 1.2. Обязательные требования по компонентам

### Web (Django)

- Центральная БД на SQLite (поддерживается PostgreSQL через `DB_ENGINE`), все изменения схемы — через миграции (`0001`–`0009`).
- 5+ связанных таблиц с `ForeignKey`, `ManyToManyField`, `OneToOneField` и явными `on_delete=CASCADE/SET_NULL`.
- DRF: `ModelSerializer`, `ModelViewSet`, `permission_classes`, JWT (`/api/token/`, `/api/token/refresh/`, `/api/register/`); access-токен действует 30 минут, refresh — 7 дней; клиенты обновляют access автоматически. Цена билета назначается сервером по цене сеанса.
- Адаптивный сайт на Bootstrap 5; шаблоны с `{% extends %}`, `{% include %}`, `{% static %}`; серверная пагинация по 6 записей.
- Секреты и настройки БД/хостов — в `.env`; кастомизированный Django Admin; CSRF-защита, ORM исключает SQL-инъекции, шаблоны экранируют XSS.

### Mobile (Android)

- Локальная БД `cinema.db` (`SQLiteOpenHelper`) с 4 таблицами: `movies`, `sessions`, `pending_movies`, `pending_bookings`; внешние ключи включены через `PRAGMA foreign_keys=ON`.
- Паттерн Repository: API → кэш SQLite при отсутствии сети; очередь отложенных операций только для сетевых ошибок (`IOException`) и автосинхронизация при восстановлении сети + кнопка «Синхронизировать». Ответы сервера `4xx/5xx` показываются пользователю и в очередь не попадают; для незавершённого билета сохраняется `server_booking_id`, чтобы повтор не создавал дубликат брони.
- Все операции с SQLite выполняются в фоновом `ExecutorService`, результаты возвращаются в главный поток; сетевые вызовы — только `enqueue()`.
- RecyclerView с кастомными адаптерами и ViewHolder; `BottomNavigationView`; сохранение состояния через `onSaveInstanceState`.
- Основные строки, цвета и светлая/тёмная темы вынесены в `strings.xml`, `colors.xml`, `values`/`values-night`; часть строковых литералов и размеров пока задаётся в layout и Java-коде (см. `doc/compliance.md`).

### Desktop (C# / WinForms)

- Многослойная архитектура: `Form1` (UI) → `ApiClient` (сервисный слой) → DTO (`System.Text.Json`).
- `HttpClient` + `async/await` для всех запросов; `try-catch` с понятными сообщениями об ошибках связи.
- `DataGridView` с привязкой к `ObservableCollection<T>`, `TabControl` (8 вкладок), `TextBox`-поиск, `ComboBox` и `DateTimePicker` в формах и для смены статуса.
- Адрес API в `CINEMA_API_URL` (приоритет) / `appsettings.json`; автообновление JWT через `/api/token/refresh/`; экспорт активной таблицы в Excel (`.xlsx`, ClosedXML).

## 1.3. Структура центральной БД

```mermaid
erDiagram
    AUTH_USER ||--o{ MOVIE : author
    AUTH_USER ||--o{ REVIEW : author
    AUTH_USER ||--o{ BOOKING : user
    AUTH_USER ||--|| CUSTOMER_PROFILE : user
    GENRE ||--o{ MOVIE : genre
    MOVIE ||--o{ REVIEW : reviews
    MOVIE ||--o{ CINEMA_SESSION : movie
    MOVIE }o--o{ TAG : tags
    CINEMA ||--o{ HALL : cinema
    HALL ||--o{ CINEMA_SESSION : hall
    CINEMA_SESSION ||--o{ BOOKING : session
    BOOKING ||--o{ TICKET : booking
    CINEMA_SESSION ||--o{ TICKET : session
```

| Таблица | Назначение | Ключевые связи |
| --- | --- | --- |
| `planner_genre` | Жанры | `owner → auth_user (PROTECT)` |
| `planner_tag` | Теги | ManyToMany с фильмами |
| `planner_movie` | Фильмы | `genre → genre (SET_NULL)`, `author → auth_user (PROTECT)` |
| `planner_review` | Отзывы | `movie → movie (CASCADE)`, `author → auth_user (PROTECT)` |
| `planner_cinema` | Кинотеатры | — |
| `planner_hall` | Залы | `cinema → cinema (CASCADE)` |
| `planner_cinemasession` | Сеансы | `movie → movie (PROTECT)`, `hall → hall (PROTECT)` |
| `planner_booking` | Бронирования | `session → session (PROTECT)`, `user → auth_user (PROTECT)` |
| `planner_ticket` | Билеты | `booking → booking (CASCADE)`, `session → session (PROTECT)` |
| `planner_customerprofile` | Профиль зрителя | `user → auth_user (ONE_TO_ONE, CASCADE)` |

## 1.4. Соответствие блокам тем

| Блок | Реализация в проекте |
| --- | --- |
| 1. Контент и общение | Отзывы (`Review`), авторство, модерация через Admin и Desktop |
| 2. Электронная коммерция | Каталог фильмов, билеты как позиции заказа, цена сеанса |
| 3. Сфера услуг | Сеансы как услуги, бронирование мест, отзывы, расписание |
| 4. Обучение и расписание | Расписание сеансов по датам, фильтры по кинотеатру и фильму |
| 5. Учёт и CRM | `/api/stats/`, `/api/users/`, CSV/Excel-отчёты, журнал действий в Admin |
| 6. Логистика и медицина | Управление залами и сеансами как ресурсами, контроль конфликтов мест |
