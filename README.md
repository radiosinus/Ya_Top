# Telegram Bot → n8n (Render)

Готовый проект: токен уже прописан в `.env` (не коммить его!).
Осталось указать `N8N_WEBHOOK_URL` локально в `.env` **или** задать его в Render → Environment.

## Быстрый старт локально
```
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python bot.py
```

## Деплой на Render (рекомендуется хранить секреты в переменных окружения)
1) Залей файлы в GitHub. Файл `.env` НЕ пушим, он уже в `.gitignore`.
2) Render → New → Background Worker → подключи репозиторий.
3) В Settings → Environment Variables:
   - TG_BOT_TOKEN = (твой токен)
   - N8N_WEBHOOK_URL = https://your-subdomain.n8n.cloud/webhook/telegram-in
4) Build Command: `pip install -r requirements.txt`
5) Start Command: `python bot.py`

## Почему бот может не стартовать
- Не задан `N8N_WEBHOOK_URL` (бот упадёт на старте с понятной ошибкой).
- Токен неверный.
- Блокировка исходящих запросов (проверь Render logs).
