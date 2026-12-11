import os, threading
from flask import Flask
import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)

app = Flask(__name__)
@app.route('/')
def home():
    return "JETLINE Bot работает"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(commands=['start'])
def start(m):
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("📸 Отправить фото заказа"))
    kb.add(KeyboardButton("📦 Мои заказы"))
    bot.send_message(m.chat.id, "🚀 JETLINE EXPRESS\n\nОтправь фото бумажки заказа.", reply_markup=kb)

@bot.message_handler(content_types=['photo'])
def photo(m):
    bot.send_message(m.chat.id, "Фото получил ✅\nНапиши номер заказа:")

@bot.message_handler(func=lambda m: True)
def all_msg(m):
    bot.send_message(m.chat.id, "Понял ✅ Заказ принят. Курьер: Бекжан / Мавлюдин")

if __name__ == "__main__":
    threading.Thread(target=run_flask).start()
    print("Бот запущен, polling...")
    bot.infinity_polling()
