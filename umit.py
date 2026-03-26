from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from datetime import datetime, timedelta
import json, os

TOKEN = "8710939217:AAHlQyIdQ4a2OZK6uvHXwJwIDn82s2y50fs"
ADMIN_ID = 123456789

DATA_FILE = "db.json"

# ---------- LOAD ----------
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        data = json.load(f)
else:
    data = {}

def save():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------- MENUS ----------
main_menu = [
    ["🧹 Tozalik", "📋 Topshiriq"],
    ["📦 Tovar qabul", "⏰ Sroklar"],
    ["📊 Statistikam"]
]

place_menu = [
    ["🧾 Kassa", "🛒 Zal"],
    ["📦 Ombor"]
]

# ---------- START ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)

    data.setdefault(user_id, {})

    if "name" not in data[user_id]:
        await update.message.reply_text("Ismingizni kiriting:")
        return

    await update.message.reply_text(
        "Bo‘limni tanlang:",
        reply_markup=ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    )

# ---------- HANDLE ----------
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text

    data.setdefault(user_id, {})
    user = data[user_id]

    # REGISTRATION
    if "name" not in user:
        user["name"] = text
        save()
        await update.message.reply_text("Familiyangizni kiriting:")
        return

    if "surname" not in user:
        user["surname"] = text
        user["clean"] = 0
        user["tasks"] = []
        user["products"] = []
        save()
        await update.message.reply_text("Ro‘yxatdan o‘tdingiz ✅",
            reply_markup=ReplyKeyboardMarkup(main_menu, resize_keyboard=True))
        return

    # STATISTIKA
    if text == "📊 Statistikam":
        await update.message.reply_text(
            f"{user['name']} {user['surname']}\n🧹 {user.get('clean',0)} marta"
        )
        return

    # TOZALIK
    if text == "🧹 Tozalik":
        await update.message.reply_text("Qayerni tozaladingiz?",
            reply_markup=ReplyKeyboardMarkup(place_menu, resize_keyboard=True))
        return

    if text in ["🧾 Kassa", "🛒 Zal", "📦 Ombor"]:
        user["last_place"] = text
        save()
        await update.message.reply_text("Endi rasm yuboring 📸")
        return

    # TOPSHIRIQ
    if text == "📋 Topshiriq":
        tasks = user.get("tasks", [])
        if not tasks:
            await update.message.reply_text("Topshiriq yo‘q")
        else:
            await update.message.reply_text("\n".join(tasks))
        return

    # TOVAR QABUL
    if text == "📦 Tovar qabul":
        await update.message.reply_text("Format:\nSut 2026-03-18 7")
        return

    # SROK
    if text == "⏰ Sroklar":
        msg = ""
        today = datetime.now()
        for p in user.get("products", []):
            exp = datetime.strptime(p["expire"], "%Y-%m-%d")
            diff = (exp - today).days
            msg += f"⚠️ {p['name']} - {p['expire']}\n" if diff <= 3 else f"{p['name']} - {p['expire']}\n"
        await update.message.reply_text(msg or "Mahsulot yo‘q")
        return

    # PRODUCT ADD
    try:
        name, date_str, days = text.split()
        exp = datetime.strptime(date_str, "%Y-%m-%d") + timedelta(days=int(days))

        user.setdefault("products", []).append({
            "name": name,
            "expire": exp.strftime("%Y-%m-%d")
        })

        save()
        await update.message.reply_text("Mahsulot qo‘shildi ✅")
    except:
        await update.message.reply_text("Format xato!")

# ---------- PHOTO ----------
async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    user = data[user_id]

    if "last_place" not in user:
        await update.message.reply_text("Avval joy tanlang!")
        return

    user["clean"] = user.get("clean", 0) + 1

    caption = f"{user['name']} {user['surname']} - {user['last_place']}"

    # Admin ga habar
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"📸 {caption}"
    )

    # Topshiriq bajarildi
    if user.get("tasks"):
        task = user["tasks"].pop(0)
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"✅ {user['name']} bajardi: {task}"
        )

    save()
    await update.message.reply_text("Qabul qilindi ✅")

# ---------- ADMIN TASK ----------
async def give_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    try:
        uid = context.args[0]
        task = " ".join(context.args[1:])

        data[uid]["tasks"].append(task)
        save()

        await context.bot.send_message(
            chat_id=int(uid),
            text=f"📋 Yangi topshiriq:\n{task}"
        )

        await update.message.reply_text("Yuborildi")
    except:
        await update.message.reply_text("Format: /task user_id text")

# ---------- MAIN ----------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("task", give_task))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
    app.add_handler(MessageHandler(filters.PHOTO, photo))

    print("PRO BOT ISHLAYAPTI 🔥")
    app.run_polling()

if __name__ == "__main__":
    main()
