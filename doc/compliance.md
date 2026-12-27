# Соответствие требованиям (состояние на 27.12.2026)

Легенда: ✅ — сделано и проверено, ⚠️ — сделано частично / требуется действие вручную, ❌ — не сделано.

## Проверка сборки и тестов (27.12.2026)

| Проверка | Результат |
| --- | --- |
| `python manage.py check` | ✅ без замечаний |
| `python manage.py makemigrations --check --dry-run` | ✅ изменений нет (9 миграций применены) |
| `python manage.py test` | ✅ 15 тестов, все прошли |
| `dotnet build` (Desktop) | ✅ 0 ошибок, 0 предупреждений |
| `gradlew assembleDebug test` (Android) | ✅ BUILD SUCCESSFUL, `app-debug.apk` собран |

## Часть 1. Общие технические требования

| Требование | Статус | Комментарий |
| --- | --- | --- |
| Django ORM, миграции | ✅ | 9 миграций `planner.0001`–`0009`, `makemigrations --check` — без изменений |
| 5+ связанных таблиц, FK/M2M/O2O, on_delete | ✅ | 25 таблиц в БД, включая `CustomerProfile` (OneToOne), `Movie.tags` (ManyToMany), справочники статусов и `AuditLog` |
| DRF ModelSerializer + ModelViewSet + права + JWT | ✅ | `/api/` router, SimpleJWT, `permission_classes` |
| Bootstrap 5, extends/include/static, пагинация | ✅ | 3 страницы сайта + вход, 6 записей на страницу |
| `.env`, кастомный Admin, CSRF/SQL/XSS | ✅ | ключ вынесен, Admin настроен, используется ORM и автоэкранирование |
| WinForms: слои, ApiClient, async/await | ✅ | `Form1` → `ApiClient` → DTO |
| JSON System.Text.Json, try-catch | ✅ | в т.ч. сообщение «Сервер временно недоступен. Повторите попытку позже» |
| DataGridView + ObservableCollection + TabControl | ✅ | 8 вкладок, привязка к ObservableCollection, редактирование через диалоги |
| DateTimePicker, ComboBox, поиск | ✅ | `DateTimePicker`, `ComboBox` статусов, `TextBox`-поиск по таблице |
| Excel/PDF отчёт | ✅ | ClosedXML, кнопка «Экспорт Excel» (PDF не реализован, требование допускает Excel **или** PDF) |
| Android: SQLite, 3–4 связанные таблицы | ✅ | 4 таблицы, FK, `PRAGMA foreign_keys=ON` |
| CRUD строго асинхронно | ✅ | `ExecutorService` + `Handler`; Retrofit `enqueue()` |
| Repository + offline-кэш | ✅ | fallback на кэш, очередь, автосинхронизация по `NetworkCallback` |
| ConstraintLayout + RecyclerView + ViewHolder | ✅ | корневые экраны на ConstraintLayout с вложенными LinearLayout; RecyclerView + кастомные адаптеры |
| BottomNavigationView, lifecycle | ✅ | 3 раздела, `onSaveInstanceState`, ориентация не зафиксирована |
| strings/colors/dimens, светлая и тёмная темы | ⚠️ | строки вынесены в `strings.xml`, цвета и темы — в `colors.xml`/`values`/`values-night`; часть размеров в разметке задана литералами, а не через `dimens.xml` |

## Часть 2. Сквозная спецификация

Выбран **Блок 3 «Сфера услуг»**: фильмы/сеансы как объекты, бронирования, отзывы, расписание, аналитика. Полный набор сущностей другого блока (Posts, Products, Courses и т.д.) в задании не требуется — достаточно одного направления. Соответствие реализовано в `doc/requirements.md` (п. 1.4).

## Часть 3. GitHub и этапы

| Требование | Статус | Комментарий |
| --- | --- | --- |
| Структура репозитория, `.gitignore`, README | ✅ | папки `web_django`, `mobile_android`, `desktop_csharp`, `doc`; комбинированный корневой `.gitignore` |
| Этапы 1–6 по коду | ✅ | БД/API, UI, интеграция, тесты, сборки выполнены |
| Репозиторий GitHub и история коммитов по этапам | ✅ | публичный репозиторий https://github.com/Korovin-Ilya/cinema-project; 6 коммитов по этапам 1–6 |
| Канбан-доска GitHub | ✅ | публичная доска https://github.com/users/Korovin-Ilya/projects/2: 11 карточек (6 этапов + публикация, релиз, доска, скриншоты, финальная проверка); Done — 9, In Progress — 1, Todo — 1 |
| Releases с APK/EXE | ✅ | релиз https://github.com/Korovin-Ilya/cinema-project/releases/tag/v1.0.0: `app-debug.apk`, `TaskManagerDesktop.exe`, `appsettings.json` |

## Часть 4. Документация в `doc/`

| Раздел | Статус |
| --- | --- |
| 1. Функциональные требования | ✅ `requirements.md` (ER-схема, таблицы, блоки тем) |
| 2. Руководство пользователя | ✅ `user_guide.md` |
| 3. Руководство sysadmin | ✅ `sysadmin.md` |
| 4. README со схемой, запуском, галереей | ⚠️ `README.md` содержит ФИО, ссылки на репозиторий и релиз, Mermaid-схему, инструкции запуска и 18 реальных скриншотов; не хватает 3 кадров Android (детали фильма, тёмная тема, обновление статуса IT-03) |

## Часть 5. Тестирование

Сценарии и автоматизация описаны в `doc/testing.md`.

| Сценарий | Статус |
| --- | --- |
| IT-01 регистрация в Android → запись в Admin → отказ не-staff в C# | ✅ бэкенд-автотесты + проверка роли в `LoginForm`; UI-часть вручную |
| IT-02 Android → C# (одна БД) | ✅ API-автотесты + ручная проверка DataGrid |
| IT-03 C# → Android (смена статуса) | ✅ PATCH из ComboBox + «Обновить» в деталях; ручная проверка |
| IT-04 offline mode Android | ✅ очередь SQLite + автосинхронизация (`App.java`) + Toast; ручная проверка |
| IT-05 обрыв связи в C# | ✅ try-catch + MessageBox с требуемым текстом; ручная проверка |
| TC-W01 валидация форм | ✅ `This field is required.`, автотест |

## Часть 6. Критерии оценки

Функционально и по интеграции проект соответствует уровню **«отлично»**: три компонента, REST API, асинхронность, offline-кэш, Excel-экспорт, миграции, тесты. Организационная часть оформлена: публичный репозиторий с 6 коммитами по этапам, публичная Канбан-доска, релиз с APK/EXE, README с ФИО и галереей. Для полного «отлично» осталось доснять 3 Android-кадра (детали фильма, тёмная тема, обновление статуса IT-03) — они отмечены в чек-листе и на Канбан-доске.
