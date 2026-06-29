# Lead Webhook Service

FastAPI-сервис для приёма заявок (лидов) через webhook, сохранения их в SQLite и логирования событий.

## 📋 Описание

Сервис принимает POST-запросы на эндпоинт `/lead`, валидирует входящие данные, сохраняет заявку в базу данных SQLite и фиксирует событие «заявка принята» в лог-файл и таблице базы данных.

## 🚀 Быстрый старт

### Установка зависимостей

```bash
cd "C:\Users\User\Desktop\мои проекты\вайбкодинг\практичка2"
venv/Scripts/pip install -r requirements.txt
```

### Настройка окружения

Создайте файл `.env` (уже есть в проекте):

```env
DATABASE_PATH=C:\Users\User\Desktop\мои проекты\AVB_bot\databaseAVB.db
EVENTS_LOG_PATH=C:\Users\User\Desktop\мои проекты\вайбкодинг\практичка2\events.log
HOST=127.0.0.1
PORT=8000
```

### Запуск сервера

```bash
# Development mode
venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

# Production mode
venv/Scripts/python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Сервер будет доступен по адресу: http://127.0.0.1:8000

## 📡 API Endpoints

### POST /lead

Принять новую заявку.

**Request Body:**
```json
{
  "name": "Ирина",
  "contact": "+79990000000",
  "source": "landing",
  "comment": "Хочу консультацию по тарифам"
}
```

**Поля:**
| Поле | Тип | Обязательное | Описание |
|------|-----|--------------|----------|
| `name` | string | ✅ | Имя клиента (1-255 символов) |
| `contact` | string | ✅ | Контактный телефон/email (1-50 символов) |
| `source` | string | ✅ | Источник заявки (1-100 символов) |
| `comment` | string | ❌ | Комментарий (до 2000 символов) |

**Responses:**

| Код | Описание | Пример ответа |
|-----|----------|---------------|
| `201` | Заявка создана | `{"id": 1, "created_at": "2026-06-29T13:09:34", "name": "Ирина", "contact": "+79990000000", "source": "landing", "comment": "Хочу консультацию по тарифам"}` |
| `400` | Ошибка валидации | `{"detail": "Invalid request data", "errors": [...]}` |
| `500` | База данных недоступна | `{"detail": "Database unavailable"}` |

**Примеры ошибок 400:**
- Отсутствует обязательное поле `contact`
- Пустое значение `name`, `contact` или `source`
- Некорректный JSON

### GET /health

Проверка состояния сервиса.

**Response:**
```json
{"status": "ok"}
```

## 🗄️ База данных

Используется SQLite. Таблицы создаются автоматически при запуске:

### `leads` — Заявки
| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Уникальный ID |
| `created_at` | TIMESTAMP | Время создания (авто) |
| `name` | TEXT NOT NULL | Имя клиента |
| `contact` | TEXT NOT NULL | Контакт |
| `source` | TEXT NOT NULL | Источник |
| `comment` | TEXT | Комментарий |

### `events` — События
| Колонка | Тип | Описание |
|---------|-----|----------|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Уникальный ID |
| `created_at` | TIMESTAMP | Время события (авто) |
| `event_type` | TEXT NOT NULL | Тип события (например, `lead_created`) |
| `message` | TEXT NOT NULL | Сообщение (например, `New lead saved: 1`) |

## 📝 Логирование

События дублируются в два места:

1. **Файл** `events.log`:
   ```
   [2026-06-29T13:09:34.123456] lead_created: New lead saved: 1
   ```

2. **Таблица** `events` в SQLite (см. выше)

Логируются:
- `lead_created` — новая заявка сохранена
- `db_error` — ошибки базы данных
- `server_error` — внутренние ошибки сервера

## 🧪 Тестирование

### Запуск всех тестов

```bash
cd "C:\Users\User\Desktop\мои проекты\вайбкодинг\практичка2"
PYTHONPATH=. venv/Scripts/pytest tests/ -v
```

### Структура тестов
| Файл | Тестов | Покрытие |
|------|--------|----------|
| `test_models.py` | 11 | Pydantic модели, валидация |
| `test_database.py` | 11 | CRUD, события, ошибки БД |
| `test_events.py` | 8 | Логирование в файл и БД |
| `test_main.py` | 10 | API эндпоинты, интеграция |

**Всего: 40 тестов** ✅

### Примеры ручных тестов (curl)

```bash
# Успешное создание заявки
curl -X POST http://127.0.0.1:8000/lead \
  -H "Content-Type: application/json" \
  -d '{"name": "Ирина", "contact": "+79990000000", "source": "landing", "comment": "Хочу консультацию"}'

# Отсутствует contact
curl -X POST http://127.0.0.1:8000/lead \
  -H "Content-Type: application/json" \
  -d '{"name": "Ирина", "source": "landing"}'

# Невалидный JSON
curl -X POST http://127.0.0.1:8000/lead \
  -H "Content-Type: application/json" \
  -d 'not json'

# Пустой contact
curl -X POST http://127.0.0.1:8000/lead \
  -H "Content-Type: application/json" \
  -d '{"name": "Ирина", "contact": "", "source": "landing"}'

# Health check
curl http://127.0.0.1:8000/health
```

## 🛠️ Технологический стек

- **Python** 3.11+
- **FastAPI** 0.111 — веб-фреймворк
- **Pydantic** 2.7 — валидация данных
- **SQLite** (stdlib) — база данных
- **Uvicorn** 0.30 — ASGI-сервер
- **Pytest** 8.2 — тестирование
- **HTTPX** 0.27 — асинхронный HTTP-клиент для тестов

## 📁 Структура проекта

```
практичка2/
├── main.py              # Точка входа FastAPI
├── models.py            # Pydantic модели (LeadCreate, LeadResponse)
├── database.py          # Работа с SQLite (CRUD, singleton)
├── events.py            # EventLogger (файл + БД)
├── requirements.txt     # Зависимости
├── .env                 # Конфигурация
├── .gitignore
├── events.log           # Лог событий (создаётся при запуске)
└── tests/
    ├── test_models.py
    ├── test_database.py
    ├── test_events.py
    └── test_main.py
```

## ⚙️ Переменные окружения

| Переменная | По умолчанию | Описание |
|------------|--------------|----------|
| `DATABASE_PATH` | `databaseAVB.db` | Путь к файлу SQLite |
| `EVENTS_LOG_PATH` | `events.log` | Путь к лог-файлу |
| `HOST` | `127.0.0.1` | Хост для сервера |
| `PORT` | `8000` | Порт для сервера |

## 🔒 Безопасность и ограничения (MVP)

> ⚠️ Это MVP версия. Для продакшена рекомендуется добавить:

- [ ] API-ключ / авторизация для webhook
- [ ] Rate limiting (slowapi)
- [ ] HTTPS / Reverse proxy (nginx)
- [ ] Миграции БД (alembic)
- [ ] Структурированное логирование (loguru)
- [ ] Метрики (Prometheus)
- [ ] Docker-образ

## 📄 Лицензия

MIT