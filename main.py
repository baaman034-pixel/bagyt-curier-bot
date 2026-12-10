import os, json
import telebot
from flask import Flask
BOT_TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
app = Flask(__name__)
COURIERS = ["Бекжан", "Мавлюдин", "Жакшылык", "Баяман"]
FILE = "orders.json"
def load():
    try:
        with open(FILE, encoding='utf-8') as f: return json.load(f)
    except: return []
def save(data):
    with open(FILE, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=2)
@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, "🚀 JETLINE EXPRESS - Админ\n\n1. Сфоткай бумажку и отправь сюда\n2. Выбери курьера\n3. Вечером пришлю отчет")
@bot.message_handler(content_types=['photo'])
def photo(m):
    from telebot import types
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("Бекжан", callback_data="courier_Бекжан"), types.InlineKeyboardButton("Мавлюдин", callback_data="courier_Мавлюдин"))
    kb.add(types.InlineKeyboardButton("Жакшылык", callback_data="courier_Жакшылык"), types.InlineKeyboardButton("Баяман", callback_data="courier_Баяман"))
    bot.send_message(m.chat.id, "📸 Фото получил!\n\nКто забрал заказ?", reply_markup=kb)
@bot.callback_query_handler(func=lambda c: c.data.startswith("courier_"))
def choose(c):
    courier = c.data.replace("courier_", "")
    orders = load()
    orders.append({"courier": courier})
    save(orders)
    bot.edit_message_text(f"✅ Заказ записан за: {courier}", c.message.chat.id, c.message.message_id)
@bot.message_handler(commands=['report'])
def report(m):
    orders = load()
    text = "📊 ОТЧЕТ JETLINE\n\n"
    total = 0
    for name in COURIERS:
        n = sum(1 for o in orders if o.get("courier")==name)
        text += f"{name}: {n} заказов\n"
        total += n
    text += f"\nИТОГО: {total} заказов"
    bot.send_message(m.chat.id, text)
@app.route('/')
def index(): return "Jetline bot is running!"
if __name__ == "__main__":
    import threading
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))).start()
    bot.infinity_polling()
