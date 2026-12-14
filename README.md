# Дневник тренировок

Веб-приложение для учёта тренировок: упражнения, подходы, веса и прогресс.
Frontend и backend в одном репозитории, данные хранятся в SQLite.

## Стек

| Слой | Технология |
| --- | --- |
| Среда выполнения | Bun 1.4 |
| Backend | REST API на `Bun.serve`, сессии в таблице `sessions` |
| База данных | SQLite (`bun:sqlite`), 5 таблиц с внешними ключами |
| Авторизация | argon2id (`Bun.password`), токен сессии в заголовке `Authorization: Bearer` |
| Frontend | HTML5, CSS3 (Grid, Flexbox), JavaScript без библиотек |
| Описание API | `openapi.json` (Swagger / Postman) и `postman_collection.json` |

## Запуск

```bash
bun install          # зависимостей нет, команда не обязательна
bun run seed.js      # демо-данные: 2 пользователя, 6 упражнений, 6 тренировок
bun run server.js    # http://127.0.0.1:3210
```

Переменные окружения: `PORT` (по умолчанию 3210), `DB_FILE` (по умолчанию `dnevnik.db`).

Демо-доступ:

- пользователь: `demo@diary.kz` / `demo1234`;
- администратор: `admin@diary.kz` / `admin1234`.

## Страницы

| Адрес | Назначение |
| --- | --- |
| `/login.html` | вход и регистрация |
| `/workouts.html` | список тренировок, итоги, поиск |
| `/workout.html?id=1` | карточка тренировки, подходы, объём |
| `/form.html` | добавление тренировки, `/form.html?id=1` — редактирование |
| `/admin.html` | пользователи и роли (только admin) |

## Структура

```
server.js      API, статика, сессии
seed.js        демонстрационные данные
openapi.json   спецификация OpenAPI 3.0
postman_collection.json
public/        страницы, стили, клиент API
```

## API

Все ответы — JSON. Коды: `200` — успех, `201` — создано, `204` — удалено,
`400` — ошибка проверки (в теле `fields`), `401` — нет входа или нет прав,
`404` — объект не найден.

| Метод и путь | Назначение |
| --- | --- |
| `POST /api/auth/register` | регистрация, возвращает токен |
| `POST /api/auth/login` | вход |
| `POST /api/auth/logout` | выход |
| `GET /api/auth/me` | текущий пользователь |
| `GET /api/exercises` | упражнения пользователя |
| `POST /api/exercises` | новое упражнение |
| `PUT /api/exercises/:id` | изменить упражнение |
| `DELETE /api/exercises/:id` | удалить упражнение |
| `GET /api/workouts?q=` | список тренировок и итоги |
| `POST /api/workouts` | создать тренировку с подходами |
| `GET /api/workouts/:id` | тренировка с подходами |
| `PUT /api/workouts/:id` | изменить тренировку |
| `DELETE /api/workouts/:id` | удалить тренировку |
| `GET /api/stats` | итоги, рекорды, объём по датам |
| `GET /api/admin/users` | пользователи (admin) |
| `PATCH /api/admin/users/:id` | сменить роль (admin) |
| `DELETE /api/admin/users/:id` | удалить пользователя (admin) |

Пример:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:3210/api/auth/login \
  -H 'content-type: application/json' \
  -d '{"email":"demo@diary.kz","password":"demo1234"}' | sed 's/.*"token":"\([^"]*\)".*/\1/')

curl -s http://127.0.0.1:3210/api/workouts -H "Authorization: Bearer $TOKEN"
```

## Скриншоты

Скриншоты страниц лежат в папке `screenshots/` и в отчёте
`Otchet_dnevnik_trenirovok_Lyan.docx`.
