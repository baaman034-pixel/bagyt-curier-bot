import os
import json
import uuid
from datetime import datetime
from flask import Flask, request
import telebot
from telebot import types

# ===== НАСТРОЙКИ - ПОМЕНЯЙ ТУТ =====
TOKEN = "8788810287:AAHCZGDldoz8UgHauKugfxS6JUatfZX-MkU"
ADMIN_ID = 8444325868  # твой Telegram ID, узнай у @userinfobot
PRICE = 250  # каждый заказ по 250 сом
COURIERS = ["Бекжан", "Мавлюдин"]
# ===================================

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)
ORDERS_FILE = "orders.json"

def load_orders():
    if not os.path.exists(ORDERS_FILE):
        return []
    with open(ORDERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_orders(orders):
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, ensure_ascii=False, indent=2)

# Временный словарь: фото -> заказ
temp = {}

# ===== 1. СТАРТ =====
@bot.message_handler(commands=['start'])
def start(m):
    bot.send_message(m.chat.id, "🚀 JETLINE EXPRESS\n\nОтправь фото бумажки заказа, я добавлю его и дам ссылку для клиента.")

# ===== 2. ФОТО БУМАЖКИ =====
@bot.message_handler(content_types=['photo'])
def photo(m):
    if m.chat.id != ADMIN_ID:
        bot.send_message(m.chat.id, "Ты не админ ❌")
        return
    photo_id = m.photo[-1].file_id
    order_id = str(len(load_orders()) + 1)  # номер заказа 1,2,3...
    temp[m.chat.id] = {"photo": photo_id, "id": order_id}

    kb = types.InlineKeyboardMarkup()
    for c in COURIERS:
        kb.add(types.InlineKeyboardButton(f"🛵 {c}", callback_data=f"courier_{c}"))
    bot.send_message(m.chat.id, f"📦 Заказ №{order_id} принят.\nВыбери курьера:", reply_markup=kb)

# ===== 3. ВЫБОР КУРЬЕРА =====
@bot.callback_query_handler(func=lambda c: c.data.startswith("courier_"))
def choose_courier(c):
    courier = c.data.replace("courier_", "")
    data = temp.get(c.message.chat.id)
    if not data:
        return
    orders = load_orders()
    new_order = {
        "id": data["id"],
        "photo": data["photo"],
        "courier": courier,
        "status": "В пути",
        "date": datetime.now().strftime("%d.%m %H:%M")
    }
    orders.append(new_order)
    save_orders(orders)

    # ССЫЛКА ДЛЯ КЛИЕНТА - как у Марс Экспресс
    # ПОМЕНЯЙ АДРЕС НА СВОЙ RENDER АДРЕС!
    base_url = os.environ.get("RENDER_EXTERNAL_URL", "https://ТВОЙ-БОТ.onrender.com")
    link = f"{base_url}/track?id={new_order['id']}"

    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("✅ Выкуп", callback_data=f"status_Выкуп_{new_order['id']}"))
    kb.add(types.InlineKeyboardButton("❌ Не выкуп", callback_data=f"status_Не выкуп_{new_order['id']}"))
    kb.add(types.InlineKeyboardButton("↩️ Возврат", callback_data=f"status_Возврат_{new_order['id']}"))

    bot.send_photo(c.message.chat.id, data["photo"],
        caption=f"📦 Заказ №{new_order['id']}\nКурьер: {courier}\nСтатус: В пути 🛵\nСумма: {PRICE} сом",
        reply_markup=kb)
    bot.send_message(c.message.chat.id, f"🔗 Ссылка для клиента:\n{link}\n\nОтправь её клиенту в WhatsApp 👆")

# ===== 4. ИЗМЕНЕНИЕ СТАТУСА =====
@bot.callback_query_handler(func=lambda c: c.data.startswith("status_"))
def change_status(c):
    _, status, order_id = c.data.split("_", 2)
    orders = load_orders()
    for o in orders:
        if o["id"] == order_id:
            o["status"] = status
            save_orders(orders)
            bot.edit_message_caption(
                caption=f"📦 Заказ №{order_id}\nКурьер: {o['courier']}\nСтатус: {status}\nСумма: {PRICE} сом",
                chat_id=c.message.chat.id, message_id=c.message.message_id,
                reply_markup=c.message.reply_markup)
            bot.answer_callback_query(c.id, f"Статус: {status}")
            return

# ===== 5. ОТЧЁТ =====
@bot.message_handler(commands=['report'])
def report(m):
    orders = load_orders()
    text = "📊 ОТЧЕТ JETLINE\n\n"
    total_money = 0
    total_orders = len(orders)
    for courier in COURIERS:
        my = [o for o in orders if o["courier"] == courier]
        vykup = len([o for o in my if o["status"] == "Выкуп"])
        ne = len([o for o in my if o["status"] == "Не выкуп"])
        voz = len([o for o in my if o["status"] == "Возврат"])
        money = vykup * PRICE
        total_money += money
        text += f"{courier}: {len(my)} зак.\nВыкуп: {vykup} | Не выкуп: {ne} | Возврат: {voz}\nДеньги: {vykup} x {PRICE} = {money} сом\n\n"
    text += f"ИТОГО: {total_orders} заказов\nИТОГО ДЕНЕГ: {total_money} сом"
    bot.send_message(m.chat.id, text)

@bot.message_handler(commands=['clear'])
def clear(m):
    save_orders([])
    bot.send_message(m.chat.id, "🗑️ Все заказы очищены. Новый день!")

# ===== 6. СТРАНИЦА ОТСЛЕЖИВАНИЯ - КАК У МАРСА =====
@app.route('/track')
def track():
    order_id = request.args.get('id')
    orders = load_orders()
    for o in orders:
        if str(o.get('id')) == str(order_id):
            status = o.get('status', 'В пути')
            emoji = "✅" if status == "Выкуп" else "❌" if status == "Не выкуп" else "↩️" if status == "Возврат" else "🛵"
            return f"""
            <html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
            <style>body{{font-family:sans-serif;text-align:center;padding:20px;background:#f5f5f5}}
            .box{{background:white;padding:25px;border-radius:15px;max-width:360px;margin:auto;box-shadow:0 2px 10px rgba(0,0,0,0.1)}}
            h1{{color:#ff6600;margin:0}} .status{{font-size:24px;font-weight:bold;margin:18px 0}}
            .row{{text-align:left;padding:8px 0;border-bottom:1px solid #eee}} .footer{{color:gray;font-size:13px;margin-top:15px}}</style></head>
            <body><div class="box">
            <h1>🚀 JETLINE EXPRESS</h1>
            <p>Ваша посылка принята</p>
            <div class="status">{emoji} {status}</div>
            <div class="row">📦 Заказ: №{order_id}</div>
            <div class="row">🛵 Курьер: {o.get('courier')}</div>
            <div class="row">💰 Сумма: {PRICE} сом</div>
            <div class="row">🕒 Дата: {o.get('date')}</div>
            <div class="footer">Статус обновляется автоматически<br>JETLINE - быстрая доставка в Оше</div>
            </div></body></html>
            """
    return "<h2 style='text-align:center'>Заказ не найден</h2><p style='text-align:center'>Проверьте ссылку</p>"

@app.route('/')
def home():
    return "JETLINE Bot работает ✅"

@app.route(f'/{TOKEN}', methods=['POST'])
def webhook():
    bot.process_new_updates([telebot.types.Update.de_json(request.stream.read().decode("utf-8"))])
    return "ok", 200

if __name__ == "__main__":
    # Для локального запуска
    bot.infinity_polling()
    # На Render запускается через gunicorn: app:app
