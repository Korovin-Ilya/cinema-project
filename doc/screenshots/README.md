# Скриншоты для защиты

Файлы лежат в этой папке (PNG). Отметка ✅ — файл уже есть, ⬜ — кадр ещё нужно снять вручную (нет запущенного Android-эмулятора/устройства).

| Файл | Что показать | Статус |
| --- | --- | --- |
| `01-web-catalog.png` | `/` — каталог с фильтрами и карточками фильмов | ✅ |
| `02-web-mobile.png` | Каталог при мобильной ширине окна (адаптивность) | ✅ |
| `02-web-filters.png` | Каталог с применённым фильтром по статусу «В прокате» | ✅ |
| `03-web-detail.png` | `/movies/1/` — описание фильма, сеансы, отзывы | ✅ |
| `04-web-schedule.png` | `/sessions/` — расписание, сгруппированное по датам | ✅ |
| `05-web-mobile-schedule.png` | Расписание при мобильной ширине окна | ✅ |
| `05-django-admin.png` | Django Admin со списком фильмов | ✅ |
| `06-android-login.png` | Экран входа | ✅ |
| `07-android-catalog.png` | Афиша с нижней навигацией (светлая тема) | ✅ |
| `08-android-detail.png` | Детали фильма и кнопка сеансов | ⬜ |
| `09-android-sessions.png` | Список сеансов | ✅ |
| `10-android-booking.png` | Форма бронирования места | ✅ |
| `11-android-profile.png` | Профиль, адрес API, очередь синхронизации | ✅ |
| `12-desktop-login.png` | Окно входа администратора | ✅ |
| `13-desktop-movies.png` | Панель администратора, вкладка «Фильмы» | ✅ |
| `14-desktop-sessions.png` | Вкладка «Сеансы» | ✅ |
| `15-desktop-analytics.png` | Вкладка «Аналитика» со сводной статистикой по кинотеатрам | ✅ |
| `16-api-swagger-or-response.png` | Ответ DRF (browsable API) на `GET /api/movies/` | ✅ |
| `17-android-catalog-dark.png` | Афиша в тёмной теме (вместе с `07` — светлая) | ⬜ |
| `18-android-status-refresh.png` | Детали фильма после смены статуса из Desktop (IT-03) | ⬜ |
| `19-desktop-status-change.png` | Вкладка «Фильмы» с ComboBox статуса и кнопкой «Сохранить статус» | ✅ |
| `20-desktop-edit-dialog.png` | Диалог редактирования фильма (ComboBox, DateTimePicker) | ✅ |

## Как доснять оставшиеся Android-кадры

1. Запустить Django (`web_django`, порт 8000) и эмулятор Android (AVD `Pixel_6` или физическое устройство).
2. Установить `mobile_android/app/build/outputs/apk/debug/app-debug.apk` (`adb install -r ...`) и войти под тестовым пользователем.
3. `08-android-detail.png` — открыть фильм из афиши; `17-android-catalog-dark.png` — включить тёмную тему в системе/эмуляторе и открыть афишу; `18-android-status-refresh.png` — сменить статус фильма в Desktop, затем нажать «Обновить» на экране деталей в Android.
4. Снять экран: `adb exec-out screencap -p > doc/screenshots/<имя>.png`.

Минимальный набор для демонстрации: `01`, `04`, `07`, `10`, `13`, `15`, `17`.
