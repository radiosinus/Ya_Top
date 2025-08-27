import os
import logging
import requests
from telebot import TeleBot, types
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(levelname)s: %(message)s')

TOKEN = os.getenv("TG_BOT_TOKEN")
N8N_WEBHOOK = os.getenv("N8N_WEBHOOK_URL")

if not TOKEN:
    raise RuntimeError("TG_BOT_TOKEN не задан. Проверь .env или переменные окружения.")
if not N8N_WEBHOOK:
    raise RuntimeError("N8N_WEBHOOK_URL не задан. Проверь .env или переменные окружения.")

bot = TeleBot(TOKEN, parse_mode="HTML")
STATE = {}

def tg_file_url(file_path: str) -> str:
    return f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"

def send_to_n8n(payload: dict) -> tuple[bool, str]:
    try:
        r = requests.post(N8N_WEBHOOK, json=payload, timeout=20)
        r.raise_for_status()
        return True, r.text
    except requests.RequestException as e:
        logging.exception("Ошибка запроса к n8n")
        return False, str(e)

@bot.message_handler(commands=['start'])
def start(message):
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("📸 Взять аватарку")
    btn2 = types.KeyboardButton("📤 Загрузить фото")
    keyboard.add(btn1, btn2)

    bot.send_message(
        message.chat.id,
        f"Привет, {message.from_user.first_name}! 👋\nКакое фото будем использовать?",
        reply_markup=keyboard
    )
    STATE[message.chat.id] = {"awaiting_photo": False}

@bot.message_handler(func=lambda msg: msg.text == "📸 Взять аватарку")
def use_avatar(message):
    photos = bot.get_user_profile_photos(message.from_user.id, limit=1)
    if photos.total_count == 0:
        bot.send_message(message.chat.id, "У тебя нет аватарки 😅 Пришли лучше своё фото.")
        STATE[message.chat.id] = {"awaiting_photo": True}
        return

    best = photos.photos[0][-1]
    file_id = best.file_id
    file_info = bot.get_file(file_id)
    file_url = tg_file_url(file_info.file_path)

    payload = {
        "source": "avatar",
        "chat_id": message.chat.id,
        "message_id": message.message_id,
        "user": {
            "id": message.from_user.id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "last_name": message.from_user.last_name,
        },
        "photo": {
            "file_id": file_id,
            "file_unique_id": best.file_unique_id,
            "file_url": file_url,
        }
    }

    bot.send_message(message.chat.id, "Окей, беру твою аватарку. Отправляю на проверку… 🔍")
    ok, resp = send_to_n8n(payload)
    if not ok:
        bot.send_message(message.chat.id, f"Не смогла достучаться до n8n 🤦‍♀️\n<code>{resp}</code>")

@bot.message_handler(func=lambda msg: msg.text == "📤 Загрузить фото")
def ask_upload(message):
    bot.send_message(message.chat.id, "Кинь мне фото, где хорошо видно лицо 📷")
    STATE[message.chat.id] = {"awaiting_photo": True}

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    best = message.photo[-1]
    file_id = best.file_id
    file_info = bot.get_file(file_id)
    file_url = tg_file_url(file_info.file_path)

    payload = {
        "source": "upload",
        "chat_id": message.chat.id,
        "message_id": message.message_id,
        "user": {
            "id": message.from_user.id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "last_name": message.from_user.last_name,
        },
        "photo": {
            "file_id": file_id,
            "file_unique_id": best.file_unique_id,
            "file_url": file_url,
            "caption": message.caption or ""
        }
    }

    bot.send_message(message.chat.id, "Спасибо! Отправляю на проверку… 🔍")
    STATE[message.chat.id] = {"awaiting_photo": False}

    ok, resp = send_to_n8n(payload)
    if not ok:
        bot.send_message(message.chat.id, f"Не получилось отправить в n8n 😢\n<code>{resp}</code>")

@bot.message_handler(func=lambda m: STATE.get(m.chat.id, {}).get("awaiting_photo") and m.content_type == 'text')
def nudge_for_photo(message):
    bot.send_message(message.chat.id, "Мне нужно именно <b>фото</b> 🙂 Пришли изображение, пожалуйста.")

if __name__ == "__main__":
    bot.infinity_polling(timeout=60, long_polling_timeout=60)
