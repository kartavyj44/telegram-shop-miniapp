# Telegram Shop Mini App

Витрина товаров, открывающаяся прямо в Telegram (Mini App), с корзиной и оформлением заказа через
нативную кнопку Telegram. Бэкенд на aiohttp, бот на aiogram — один процесс, один Docker-контейнер.

## Features

- Каталог с категориями и поиском, отдаётся бэкендом (`GET /api/products`)
- Корзина отдельным экраном (`BackButton` для возврата), тема подстраивается под Telegram (light/dark)
  через CSS-переменные
- Оформление заказа через `MainButton`, сумма всегда пересчитывается на сервере
- Подпись `initData` проверяется на бэкенде (HMAC-SHA256) — заказ нельзя подделать без токена бота
- История заказов клиента со статусами (`GET /api/orders/mine`)
- Админу: уведомление о новом заказе с кнопкой «Выполнено», `/orders`, `/stats`
- Haptic feedback на действиях, skeleton-заглушки при загрузке каталога
- Docker, тесты (pytest), CI (GitHub Actions)

## Requirements

- Python 3.12+
- aiogram 3, aiohttp
- HTTPS-адрес для фронтенда (Telegram не открывает Mini App по http:// или localhost)

## Installation

```bash
pip install -r requirements.txt
cp .env.example .env
```

В `.env`:
- `BOT_TOKEN` — от [@BotFather](https://t.me/BotFather)
- `ADMIN_IDS` — через запятую, если админов несколько
- `WEBAPP_URL` — публичный HTTPS-адрес этого приложения (для локальной разработки — туннель, например
  `ngrok http 8080`, и полученный `https://...ngrok...` адрес)

```bash
python -m bot.main
```

Бэкенд поднимется на `PORT` (по умолчанию 8080) и будет одновременно раздавать фронтенд и API, бот в том же
процессе запустит polling и выставит кнопку меню на открытие приложения.

## Docker

```bash
docker compose up -d --build
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

`tests/test_security.py` вручную собирает подписанный `initData` по алгоритму Telegram и проверяет, что
бэкенд принимает валидную подпись и отклоняет подделанную.

## Structure

```
bot/
  config.py
  storage.py       — SQLite (async): товары, заказы, статусы
  security.py        — валидация initData
  api.py               — HTTP-роуты: /api/products, /api/order, /api/orders/mine, статика
  handlers.py            — /start, /help, кнопка запуска приложения
  admin.py                 — /orders, /stats, отметка заказа выполненным
  main.py                    — aiohttp-сервер + aiogram polling в одном процессе
webapp/
  index.html
  style.css
  app.js               — каталог/корзина/история заказов, MainButton, BackButton, HapticFeedback
tests/
```
