# Storycraft Backend (FastAPI + Sora 2)

Бэкенд для storycraft.space:
- FastAPI + async SQLAlchemy + Postgres (remote)
- Авторизация/регистрация (email+пароль, вход через Google)
- Профиль, смена пароля, восстановление по коду на почту (SMTP Gmail)
- Генерация видео через Sora 2 / Sora 2 Pro (text-to-video, image-to-video)
- Публикация в community, лайки, комментарии
- VFX и Style пресеты + кастомные стили пользователя
- Кредиты / баланс / транзакции
- Простое кэширование community и списка видео пользователя
- Dockerfile + docker-compose (API, pgAdmin, Grafana)
- Скрипты для создания/пересоздания базы

## Быстрый старт

```bash
cp .env .env
# поправь значения (SECRET_KEY, OPENAI_API_KEY, GOOGLE_* и т.д.)

docker compose up --build
```

API по умолчанию поднимается на `http://localhost:8000`.

Основные ручки (без полного списка):

- `POST /auth/register` — регистрация (email/username/password)
- `POST /auth/login` — логин по email/паролю
- `POST /auth/google` — логин по коду Google OAuth
- `GET /auth/google/callback` — callback-ручка для Google (если нужно прямой редирект)
- `POST /auth/forgot-password` — отправка кода на почту
- `POST /auth/reset-password` — смена пароля по коду
- `POST /auth/change-password` — смена пароля по старому
- `GET /profile/me`, `PATCH /profile/me` — профиль

Видео / Sora:

- `POST /videos/text` — text-to-video (prompt, model, size, seconds, vfx_id, style_id)
- `POST /videos/image` — image-to-video (multipart: file + параметры)
- `GET /videos/{video_id}` — статус + (при готовности) скачивание с Sora и сохранение в local storage
- `GET /videos/{video_id}/download` — скачать mp4
- `POST /videos/{video_id}/publish` — опубликовать в community
- `GET /videos/me/list` — все completed-видео пользователя (кэшируется)

Community:

- `GET /community/videos` — список опубликованных видео (username, prompt, лайки, комментарии)
- `POST /community/videos/{id}/like`, `DELETE /community/videos/{id}/like`
- `GET /community/videos/{id}/comments`, `POST /community/videos/{id}/comments`

VFX / Styles:

- `GET /vfx/` — все VFX-пресеты
- `GET /styles/` — системные стили + пользовательские
- `POST /styles/` — создать свой стиль (название + prompt)

Баланс / кредиты:

- `GET /billing/balance` — текущие кредиты
- `POST /billing/topup` — пополнение (amount + currency: RUB/KZT/USD)
- `GET /billing/transactions` — история транзакций

Скрипты БД:

- `python -m scripts.create_db` — создать таблицы и засеять VFX/Styles
- `python -m scripts.reset_db` — полностью дропнуть и пересоздать схемы

База данных берётся из `DATABASE_URL` (remote Postgres). Sora использует `OPENAI_API_KEY` и (опционально) `OPENAI_BASE_URL`.
