# Соответствие требованиям (состояние на 27.12.2026)

Легенда: ✅ — сделано и проверено, ⚠️ — сделано частично / требуется действие вручную, ❌ — не сделано.

## Проверка сборки и тестов (27.12.2026)

| Проверка | Результат |
| --- | --- |
| `python manage.py check` | ✅ без замечаний |
| `python manage.py makemigrations --check --dry-run` | ✅ изменений нет (9 миграций применены) |
| `python manage.py test` | ✅ 17 тестов, все прошли |
| `dotnet build` (Desktop) | ⚠️ после правок JWT refresh и `DeleteAsync` требуется пересборка на ПК с .NET SDK |
| `gradlew assembleDebug test` (Android) | ⚠️ после правок JWT refresh, офлайн-очереди и Snackbar требуется пересборка на ПК с JDK/Android SDK |

## Часть 1. Общие технические требования

| Требование | Статус | Комментарий |
| --- | --- | --- |
| Django ORM, миграции | ✅ | 9 миграций `planner.0001`–`0009`, `makemigrations --check` — без изменений |
| 5+ связанных таблиц, FK/M2M/O2O, on_delete | ✅ | 25 таблиц в БД, включая `CustomerProfile` (OneToOne), `Movie.tags` (ManyToMany), справочники статусов и `AuditLog` |
| DRF ModelSerializer + ModelViewSet + права + JWT | ✅ | `/api/` router, SimpleJWT, `permission_classes`; access 30 минут, refresh 7 дней; Android и Desktop автоматически обновляют access через `/api/token/refresh/`; цена билета назначается сервером по сеансу |
| Bootstrap 5, extends/include/static, пагинация | ✅ | 3 страницы сайта + вход, 6 записей на страницу |
| `.env`, кастомный Admin, CSRF/SQL/XSS | ✅ | ключ вынесен, Admin настроен, используется ORM и автоэкранирование |
| WinForms: слои, ApiClient, async/await | ✅ | `Form1` → `ApiClient` → DTO |
| JSON System.Text.Json, try-catch | ✅ | refresh JWT при `401`; общий обработчик сетевых ошибок для Get/Post/Put/Patch/Delete; сообщение «Сервер временно недоступен. Повторите попытку позже» |
| DataGridView + ObservableCollection + TabControl | ✅ | 8 вкладок, привязка к ObservableCollection, редактирование через диалоги |
| DateTimePicker, ComboBox, поиск | ✅ | `DateTimePicker`, `ComboBox` статусов, `TextBox`-поиск по таблице |
| Excel/PDF отчёт | ✅ | ClosedXML, кнопка «Экспорт Excel» (PDF не реализован, требование допускает Excel **или** PDF) |
| Android: SQLite, 3–4 связанные таблицы | ✅ | 4 таблицы; `sessions → movies` и `pending_bookings → sessions` — внешние ключи, `pending_movies` — служебная очередь; `PRAGMA foreign_keys=ON` |
| CRUD строго асинхронно | ✅ | `ExecutorService` + `Handler`; Retrofit `enqueue()` |
| Repository + offline-кэш | ✅ | fallback на кэш; в очередь попадают только сетевые ошибки (`IOException`), ответы `4xx/5xx` показываются пользователю; автосинхронизация по `NetworkCallback`; `server_booking_id` предотвращает дубликат брони; сообщения — Material Snackbar |
| ConstraintLayout + RecyclerView + ViewHolder | ✅ | корневые экраны на ConstraintLayout с вложенными LinearLayout; RecyclerView + кастомные адаптеры |
| BottomNavigationView, lifecycle | ✅ | 3 раздела, `onSaveInstanceState`, ориентация не зафиксирована |
| strings/colors/dimens, светлая и тёмная темы | ⚠️ | цвета и темы — в `colors.xml`/`values`/`values-night`; часть строковых литералов и размеров в разметке пока задана в коде, а не через `strings.xml`/`dimens.xml` |

## Часть 2. Сквозная спецификация

Выбран **Блок 3 «Сфера услуг»**: фильмы/сеансы как объекты, бронирования, отзывы, расписание, аналитика. Полный набор сущностей другого блока (Posts, Products, Courses и т.д.) в задании не требуется — достаточно одного направления. Соответствие реализовано в `doc/requirements.md` (п. 1.4).

## Часть 3. GitHub и этапы

| Требование | Статус | Комментарий |
| --- | --- | --- |
| Структура репозитория, `.gitignore`, README | ✅ | папки `web_django`, `mobile_android`, `desktop_csharp`, `doc`; комбинированный корневой `.gitignore` |
| Этапы 1–6 по коду | ✅ | БД/API, UI, интеграция, тесты, сборки выполнены |
| Репозиторий GitHub и история коммитов по этапам | ✅ | публичный репозиторий https://github.com/Korovin-Ilya/cinema-project; коммиты по этапам 1–6 |
| Канбан-доска GitHub | ✅ | публичная доска https://github.com/users/Korovin-Ilya/projects/2: 11 карточек (6 этапов + публикация, релиз, доска, скриншоты, финальная проверка); Done — 9, In Progress — 1, Todo — 1 |
| Releases с APK/EXE | ✅ | релиз https://github.com/Korovin-Ilya/cinema-project/releases/tag/v1.0.0: `app-debug.apk`, `TaskManagerDesktop.exe`, `appsettings.json` (после правок 27.12.2026 артефакты нужно пересобрать) |

## Часть 4. Документация в `doc/`

| Раздел | Статус |
| --- | --- |
| 1. Функциональные требования | ✅ `requirements.md` (ER-схема, таблицы, блоки тем) |
| 2. Руководство пользователя | ✅ `user_guide.md` |
| 3. Руководство sysadmin | ✅ `sysadmin.md` |
| 4. README со схемой, запуском, галереей | ⚠️ `README.md` содержит ФИО, ссылки на репозиторий и релиз, Mermaid-схему, инструкции запуска и реальные скриншоты; в `doc/screenshots/` 19 PNG, но не хватает 3 Android-кадров (детали фильма, тёмная тема, обновление статуса IT-03) |

## Часть 5. Тестирование

Сценарии и автоматизация описаны в `doc/testing.md`.

| Сценарий | Статус |
| --- | --- |
| IT-01 регистрация в Android → запись в Admin → отказ не-staff в C# | ✅ бэкенд-автотесты + проверка роли в `LoginForm`; UI-часть вручную |
| IT-02 Android → C# (одна БД) | ✅ API-автотесты + ручная проверка DataGrid |
| IT-03 C# → Android (смена статуса) | ✅ PATCH из ComboBox + «Обновить» в деталях; ручная проверка |
| IT-04 offline mode Android | ✅ очередь SQLite только при сетевых ошибках + автосинхронизация (`App.java`) + Snackbar; ручная проверка |
| IT-05 обрыв связи в C# | ✅ общий обработчик сетевых ошибок (включая `DeleteAsync`) + MessageBox с требуемым текстом; ручная проверка |
| TC-W01 валидация форм | ✅ `This field is required.`, автотест |

## Часть 6. Критерии оценки

После исправления критичных дефектов (автообновление JWT в обоих клиентах, серверная цена билета, офлайн-очередь только для сетевых сбоев, Snackbar вместо Toast) техническая часть близка к уровню **«отлично»**: три компонента, REST API, асинхронность, offline-кэш, Excel-экспорт, миграции, 17 автотестов. Организационная часть оформлена: публичный репозиторий с коммитами по этапам, публичная Канбан-доска, релиз с APK/EXE, README с ФИО и галереей.

Для полного «отлично» остаются: пересобрать APK/EXE после правок и обновить Release; доснять 3 Android-кадра; закрыть оставшиеся пробелы Блока 3 (форма отзыва в Android, `SearchView`/`DatePicker`/`TimePicker`, фильтр по рейтингу и кабинет партнёра на сайте, сетка бронирования по часам/дням в Desktop) и доработать редактирование `DataGridView`/фильтры Desktop.
