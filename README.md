<div align="center">

# 🍣 NAGANO BOT

### Production-ready Telegram-бот для приёма заказов ресторана доставки

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![aiogram](https://img.shields.io/badge/aiogram-3.x-2CA5E0?style=for-the-badge&logo=telegram&logoColor=white)](https://aiogram.dev)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://docker.com)
[![YooKassa](https://img.shields.io/badge/YooKassa-Payments-8B5CF6?style=for-the-badge)](https://yookassa.ru)

Коммерческая разработка для **ресторана «НАГАНО»** (Каменск-Уральский, [nagano66.ru](https://nagano66.ru)).  
Полный цикл заказа: каталог → корзина → оформление → онлайн-оплата → уведомление на кухню.

</div>

---

## Содержание

- [О проекте](#о-проекте)
- [Возможности](#возможности)
- [Стек технологий](#стек-технологий)
- [Архитектура](#архитектура)
- [Быстрый старт](#быстрый-старт)
- [Переменные окружения](#переменные-окружения)
- [Структура проекта](#структура-проекта)
- [Модель данных](#модель-данных)
- [Платёжная интеграция](#платёжная-интеграция)
- [Уведомления администратора](#уведомления-администратора)
- [Деплой](#деплой)

---

## О проекте

Бот разработан на заказ как замена телефонным заказам и устаревшей веб-форме. Система обрабатывает входящие заказы в автономном режиме: принимает оплату, уведомляет кухню и отслеживает статус доставки — без участия оператора.

**Заказчик:** ресторан доставки «НАГАНО», г. Каменск-Уральский  
**Формат:** суши, роллы, пицца, бургеры, вок — 9 категорий, 37 позиций

---

## Возможности

### Для покупателей

- **Каталог** — сетка категорий с emoji, постраничный список товаров (по 5), фото + вес + цена
- **Корзина** — изменение количества `+` / `−`, удаление позиций, очистка с подтверждением; сохраняется между сессиями в PostgreSQL
- **Оформление заказа** — FSM-флоу из 4 шагов: имя → телефон (валидация regex) → адрес → комментарий → подтверждение
- **Онлайн-оплата** — ЮКасса: внешняя ссылка (`link`) или Telegram Payments (`invoice`), переключается через `.env`
- **История заказов** — последние 10 заказов с актуальным статусом
- **Уведомления** — push при смене статуса доставки

### Для администратора

- Мгновенное уведомление о каждом оплаченном заказе с полным составом и суммой
- Inline-кнопки управления: `✅ Принят` · `🚴 Курьер` · `✔️ Доставлен` · `❌ Отменить`
- Автоматическая отправка статуса клиенту при каждом нажатии

### Технические

- Webhook-режим на HTTPS — минимальная задержка
- Антиспам: 1 запрос/сек на пользователя (ThrottlingMiddleware)
- Верификация IP вебхуков ЮКасса (whitelist официальных диапазонов)
- Redis FSM Storage — готов к горизонтальному масштабированию
- Alembic-миграции — безопасные изменения схемы без потери данных
- Structlog — структурированное логирование

---

## Стек технологий

| Слой | Технология | Версия |
|---|---|---|
| Язык | Python | 3.12 |
| Telegram-фреймворк | aiogram (async, webhook) | 3.13.x |
| База данных | PostgreSQL | 16-alpine |
| ORM / драйвер | SQLAlchemy + asyncpg | 2.0.x / 0.30.x |
| Миграции | Alembic | 1.14.x |
| Платёжный шлюз | ЮКасса SDK | 3.4.x |
| Веб-сервер | aiohttp (встроен в aiogram) | 3.10.x |
| Reverse proxy | Nginx | alpine |
| Контейнеризация | Docker Compose | v3.9 |
| Конфигурация | pydantic-settings | 2.6.x |
| Логирование | structlog | 24.4.x |
| FSM Storage (prod) | Redis | 7-alpine |

---

## Архитектура

### Поток обработки заказа

```
Пользователь          Bot                    ЮКасса        Администратор
     │                  │                       │                 │
     ├─ /start ────────>│                       │                 │
     ├─ Каталог ────────>│                       │                 │
     ├─ Корзина ────────>│                       │                 │
     ├─ Оформить ───────>│ создаёт Order         │                 │
     │                  ├─ create_payment ──────>│                 │
     │<─ ссылка ─────────│<─ confirmation_url ───│                 │
     ├─ [оплачивает] ──────────────────────────>│                 │
     │                  │<─ webhook.succeeded ───│                 │
     │                  ├─ Order → PAID          │                 │
     │<─ ✅ подтверждение│                       │                 │
     │                  ├────────────────────────────────> уведомление
     │                  │                       │        [кнопки статуса]
     │<─ статус ─────────│<───────────────────────────────────────│
```

---

## Быстрый старт

### Требования

- Docker + Docker Compose
- Домен с SSL-сертификатом (Let's Encrypt)
- Бот от [@BotFather](https://t.me/BotFather)
- Аккаунт [ЮКасса](https://yookassa.ru) с подключённым магазином

### 1. Клонирование

```bash
git clone https://github.com/kiberars/Nagano_TG_Bot.git
cd Nagano_TG_Bot
```

### 2. Настройка окружения

```bash
cp .env.example .env
# Заполнить .env — см. раздел «Переменные окружения»
```

### 3. SSL-сертификат

```bash
# Если certbot ещё не настроен:
certbot certonly --standalone -d your-domain.com

# Убедиться что путь совпадает с nginx/default.conf:
# /etc/letsencrypt/live/your-domain.com/fullchain.pem
```

### 4. Запуск

```bash
docker-compose up -d

# Проверить статус сервисов:
docker-compose ps

# Убедиться что вебхук установлен:
docker-compose logs bot | grep webhook
```

### 5. Заполнение меню (первый запуск)

```bash
docker-compose run bot python -m bot.seed
```

### 6. Настройка вебхука ЮКасса

В личном кабинете ЮКасса указать URL для уведомлений:

```
https://your-domain.com/yukassa/webhook
```

---

## Переменные окружения

Скопируйте `.env.example` в `.env` и заполните:

```env
# Telegram
BOT_TOKEN=                          # токен от @BotFather
WEBHOOK_HOST=https://your-domain.com
WEBHOOK_PATH=/webhook/telegram
ADMIN_CHAT_ID=                      # ваш Telegram ID

# PostgreSQL
POSTGRES_USER=nagano
POSTGRES_PASSWORD=                  # придумайте пароль
POSTGRES_DB=nagano_bot
POSTGRES_HOST=db
POSTGRES_PORT=5432

# ЮКасса
YUKASSA_SHOP_ID=
YUKASSA_SECRET_KEY=
YUKASSA_RETURN_URL=https://your-domain.com/payment/success
PAYMENT_METHOD=link                 # link | invoice

# App
APP_HOST=0.0.0.0
APP_PORT=8080
LOG_LEVEL=INFO
FSM_STORAGE=memory                  # memory | redis
REDIS_URL=redis://redis:6379/0
```

| Переменная | Описание |
|---|---|
| `PAYMENT_METHOD=link` | Оплата через redirect-ссылку ЮКасса |
| `PAYMENT_METHOD=invoice` | Нативный Telegram Payments |
| `FSM_STORAGE=redis` | Включает Redis-сервис в compose, FSM переживает рестарты |

---

## Структура проекта

```
nagano_bot/
├── bot/
│   ├── main.py                  # точка входа: aiohttp + aiogram webhook
│   ├── config.py                # pydantic-settings, валидация .env
│   ├── seed.py                  # заполнение меню при первом запуске
│   ├── database/
│   │   ├── models.py            # SQLAlchemy ORM-модели
│   │   ├── session.py           # async engine + session factory
│   │   └── repo/
│   │       ├── product.py       # CRUD категорий и товаров
│   │       ├── cart.py          # CRUD корзины
│   │       ├── order.py         # CRUD заказов
│   │       └── user_repo.py     # CRUD пользователей
│   ├── handlers/
│   │   ├── start.py             # /start, главное меню, контакты
│   │   ├── catalog.py           # каталог с inline-пагинацией
│   │   ├── cart.py              # корзина: просмотр, изменение, очистка
│   │   ├── checkout.py          # FSM оформления заказа
│   │   ├── payment.py           # создание платежа, pre_checkout, successful_payment
│   │   └── admin.py             # смена статуса заказа администратором
│   ├── keyboards/
│   │   ├── catalog_kb.py        # inline-клавиатура каталога + пагинация
│   │   ├── cart_kb.py           # inline-клавиатура корзины
│   │   └── checkout_kb.py       # reply и inline для оформления и оплаты
│   ├── middlewares/
│   │   ├── db.py                # DBSessionMiddleware
│   │   └── throttling.py        # 1 req/sec на пользователя
│   ├── services/
│   │   ├── payment_service.py   # создание и проверка платежа ЮКасса
│   │   └── notification.py      # уведомления клиенту и администратору
│   └── webhooks/
│       └── yukassa_webhook.py   # POST /yukassa/webhook + IP-верификация
├── alembic/
│   ├── env.py
│   └── versions/
│       └── 0001_initial.py      # начальная миграция всех таблиц
├── nginx/
│   └── default.conf             # HTTPS + HTTP→HTTPS редирект + проксирование
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── requirements.txt
└── .env.example
```

---

## Модель данных

```
Category(id, name, slug, emoji, sort_order)
  └─< Product(id, category_id, name, description, price,
              photo_url, weight_grams, is_available, sort_order)

User(id, telegram_id, username, full_name, phone, created_at)
  ├─< Cart(id, user_id, created_at)
  │     └─< CartItem(id, cart_id, product_id, quantity)
  └─< Order(id, user_id, status, delivery_address, comment,
             total_amount, payment_id, payment_status,
             customer_name, customer_phone, created_at)
              └─< OrderItem(id, order_id, product_id, quantity, price_snapshot, product_name_snapshot)
```

**Order.status:** `NEW` → `PAID` → `IN_PROGRESS` → `DELIVERED` → `CANCELLED`  
**Order.payment_status:** `PENDING` → `SUCCEEDED` → `CANCELLED` → `REFUNDED`

---

## Платёжная интеграция

### Режим `link` (рекомендуется)

1. При нажатии «Оплатить» бот создаёт платёж через YooKassa SDK
2. Пользователь получает inline-кнопку с `confirmation_url`
3. После оплаты ЮКасса отправляет `POST /yukassa/webhook`
4. Бот проверяет IP источника, обновляет статус заказа, уведомляет стороны

### Режим `invoice`

1. Бот вызывает `bot.send_invoice()` с `provider_token` ЮКасса
2. Telegram обрабатывает оплату нативно
3. Бот получает `successful_payment` и обновляет заказ

### Верификация вебхука ЮКасса

Входящие запросы проверяются по IP-адресу. Разрешённые диапазоны:

```
185.71.76.0/27
185.71.77.0/27
77.75.153.0/25
77.75.156.11/32
77.75.156.35/32
77.75.154.128/25
2a02:5180::/32
```

Запросы с посторонних адресов получают `HTTP 403`.

---

## Уведомления администратора

При успешной оплате в `ADMIN_CHAT_ID` приходит сообщение:

```
🆕 ЗАКАЗ #1042 — ✅ ОПЛАЧЕН

👤 Клиент: Иван Петров
📱 Телефон: +7 912 345-67-89
📍 Адрес: ул. Советская, 15, кв. 42
💬 Комментарий: Домофон не работает

🛒 Состав заказа:
• Ролл Нагано × 2 — 500 ₽
• Пицца Пепперони (30 см) × 1 — 550 ₽
• Кола 0.5л × 2 — 120 ₽

💰 Итого: 1 170 ₽
💳 Оплата: SUCCEEDED
🆔 Payment ID: 2a000000-0000-0000-0000-000000000001
⏰ Время заказа: 19:42 (UTC+5)
```

С inline-кнопками: `✅ Принят в работу` · `🚴 Передан курьеру` · `✔️ Доставлен` · `❌ Отменить`

При нажатии любой кнопки — статус обновляется в БД и клиенту уходит push-уведомление.

---

## Деплой

### Сервисы docker-compose

| Сервис | Образ | Назначение |
|---|---|---|
| `bot` | build: . | Python-приложение, aiogram + aiohttp |
| `db` | postgres:16-alpine | PostgreSQL, healthcheck |
| `nginx` | nginx:alpine | Reverse proxy, SSL-терминация |
| `redis` | redis:7-alpine | FSM Storage (профиль `redis`) |

```bash
# Запуск с Redis FSM:
FSM_STORAGE=redis docker-compose --profile redis up -d

# Просмотр логов:
docker-compose logs -f bot

# Ручной запуск миграций:
docker-compose run bot alembic upgrade head

# Пересборка после изменений:
docker-compose up -d --build bot
```

### Nginx

Конфиг проксирует два маршрута:

```
POST /webhook/telegram  →  bot:8080/webhook/telegram
POST /yukassa/webhook   →  bot:8080/yukassa/webhook
```

HTTP автоматически редиректится на HTTPS. Остальные пути возвращают 404.

---

<div align="center">

Коммерческая разработка · Python / aiogram 3.x / PostgreSQL / YooKassa / Docker

</div>
