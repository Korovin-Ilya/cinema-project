# REST API

Базовый адрес: `http://127.0.0.1:8000/`. Формат JSON. Для защищённых методов передавайте заголовок:

```http
Authorization: Bearer <access>
```

## Аутентификация

| Метод | Путь | Описание |
| --- | --- | --- |
| POST | `/api/register/` | Создать пользователя, вернуть `user`, `access`, `refresh` |
| POST | `/api/token/` | Получить `access`/`refresh` по `username`/`password` |
| POST | `/api/token/refresh/` | Обновить `access` по `refresh` |

Access-токен действует 30 минут, refresh — 7 дней. При ответе `401` Android-клиент (OkHttp `Authenticator`) и Desktop (`ApiClient`) автоматически вызывают `/api/token/refresh/` и повторяют исходный запрос.

Пример входа:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/token/ -Method Post `
  -ContentType application/json `
  -Body '{"username":"admin","password":"pass12345"}'
```

## Ресурсы

DRF router предоставляет CRUD для:

- `/api/genres/`, `/api/tags/`, `/api/movies/`, `/api/reviews/`
- `/api/cinemas/`, `/api/halls/`, `/api/sessions/`
- `/api/bookings/`, `/api/tickets/`
- `/api/users/` — только чтение, только staff

Дополнительно:

- `/api/stats/` — GET, только staff; возвращает `{movies, sessions, halls, bookings, tickets, users}`.
- `/api/stats/cinemas/` — GET, только staff; сводка по кинотеатрам (`cinema`, `sessions_count`, `tickets_count`, `revenue`, `avg_ticket`), необязательный фильтр `cinema`.

### Фильтры

| Ресурс | Параметры |
| --- | --- |
| movies | `q` или `search`, `genre`, `tag`, `status` (`soon`, `now`, `archive`) |
| sessions | `movie`, `hall`, `cinema`, `date` (YYYY-MM-DD) |
| halls | `cinema` |
| reviews | `movie` |
| genres, tags | `search` |

Фильтры реализованы в `planner/filters.py` и используются также HTML-страницами `/` и `/sessions/`.

### Примеры

```http
GET /api/movies/?q=матрица&status=now
GET /api/sessions/?cinema=1&date=2026-11-25
POST /api/bookings/  {"session": 1}
POST /api/tickets/   {"booking": 1, "session": 1, "row": 2, "seat_number": 5}
```

Цена билета не принимается от клиента: сервер всегда записывает в билет цену выбранного сеанса. Если поле `price` всё же передано, оно игнорируется; в ответе возвращается фактическая цена.

## Права доступа

- Чтение ресурсов доступно всем.
- Создание/изменение фильмов, жанров, тегов, отзывов — любой авторизованный пользователь.
- Кинотеатры, залы, сеансы — только staff; остальные получают `403`.
- Бронирования и билеты видны только владельцу или staff.
- Нельзя добавить билет к чужому бронированию, занятому месту, архивному фильму, неактивному залу или отменённому сеансу.
- Цена билета всегда равна цене сеанса; подмена цены через JSON невозможна.

## Ошибки

DRF возвращает `400` с полями валидации, `401` без токена, `403` при недостатке прав и `404` для несуществующих объектов. Пример занятого места:

```json
{"seat_number": ["Это место уже продано на данный сеанс."]}
```
