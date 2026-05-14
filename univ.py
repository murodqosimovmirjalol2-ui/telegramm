from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from datetime import datetime
import json
import os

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
    ["📦 Tovarlar ro‘yxati", "📊 Statistikam"]
]

main_keyboard = ReplyKeyboardMarkup(
    main_menu,
    resize_keyboard=True
)

place_menu = ReplyKeyboardMarkup([
    ["🧾 Kassa", "🛒 Zal"],
    ["📦 Ombor"],
    ["⬅️ Orqaga"]
], resize_keyboard=True)

back_menu = ReplyKeyboardMarkup([
    ["⬅️ Orqaga"]
], resize_keyboard=True)

# ---------- START ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = str(update.effective_user.id)

    data.setdefault(user_id, {})

    if "name" not in data[user_id]:
        await update.message.reply_text(
            "Ismingizni kiriting:"
        )
        return

    await update.message.reply_text(
        "Bo‘limni tanlang:",
        reply_markup=main_keyboard
    )

# ---------- HANDLE ----------
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = str(update.effective_user.id)
    text = update.message.text

    data.setdefault(user_id, {})
    user = data[user_id]

    # ---------- REGISTRATION ----------
    if "name" not in user:

        user["name"] = text
        save()

        await update.message.reply_text(
            "Familiyangizni kiriting:"
        )
        return

    if "surname" not in user:

        user["surname"] = text
        user["clean"] = 0
        user["tasks"] = []
        user["products"] = []
        user["product_codes"] = {}

        save()

        await update.message.reply_text(
            "Ro‘yxatdan o‘tdingiz ✅",
            reply_markup=main_keyboard
        )
        return

    # ---------- ORQAGA ----------
    if text == "⬅️ Orqaga":

        await update.message.reply_text(
            "Bosh menu ✅",
            reply_markup=main_keyboard
        )
        return

    # ---------- STATISTIKA ----------
    if text == "📊 Statistikam":

        await update.message.reply_text(
            f"👤 {user['name']} {user['surname']}\n\n"
            f"🧹 Tozalik: {user.get('clean',0)} marta\n"
            f"📦 Tovarlar: {len(user.get('products',[]))} ta",
            reply_markup=back_menu
        )
        return

    # ---------- TOZALIK ----------
    if text == "🧹 Tozalik":

        await update.message.reply_text(
            "Qayerni tozaladingiz?",
            reply_markup=place_menu
        )
        return

    if text in ["🧾 Kassa", "🛒 Zal", "📦 Ombor"]:

        user["last_place"] = text
        save()

        await update.message.reply_text(
            "Endi rasm yuboring 📸",
            reply_markup=back_menu
        )
        return

    # ---------- TOPSHIRIQ ----------
    if text == "📋 Topshiriq":

        tasks = user.get("tasks", [])

        if not tasks:
            await update.message.reply_text(
                "Topshiriq yo‘q",
                reply_markup=back_menu
            )
        else:
            await update.message.reply_text(
                "\n".join(tasks),
                reply_markup=back_menu
            )

        return

    # ---------- TOVAR QABUL ----------
    if text == "📦 Tovar qabul":

        await update.message.reply_text(
            "Yangi tovar qo‘shish:\n"
            "12345 Sut\n\n"
            "Srok qo‘shish:\n"
            "12345 2026-05-20",
            reply_markup=back_menu
        )
        return

    # ---------- SROKLAR ----------
    if text == "⏰ Sroklar":

        today = datetime.now()

        products = user.get("products", [])
        new_products = []

        msg = ""

        for p in products:

            exp = datetime.strptime(
                p["expire"],
                "%Y-%m-%d"
            )

            diff = (exp - today).days

            # 5 kundan oshsa o‘chadi
            if diff < -5:
                continue

            # qoladigan mahsulot
            new_products.append(p)

            if diff < 0:

                msg += (
                    f"❌ O‘tgan:\n"
                    f"{p['name']} | {p['expire']}\n\n"
                )

            elif diff <= 3:

                msg += (
                    f"⚠️ Yaqin:\n"
                    f"{p['name']} | {p['expire']}\n\n"
                )

            else:

                msg += (
                    f"✅ {p['name']} | "
                    f"{p['expire']}\n"
                )

        # yangilangan baza
        user["products"] = new_products
        save()

        await update.message.reply_text(
            msg or "Mahsulot yo‘q",
            reply_markup=back_menu
        )
        return

    # ---------- TOVARLAR RO‘YXATI ----------
    if text == "📦 Tovarlar ro‘yxati":

        products = user.get("products", [])

        if not products:

            await update.message.reply_text(
                "Tovar yo‘q",
                reply_markup=back_menu
            )
            return

        msg = ""

        for p in products:

            msg += (
                f"{p['code']} | "
                f"{p['name']} | "
                f"{p['expire']}\n"
            )

        await update.message.reply_text(
            msg,
            reply_markup=back_menu
        )
        return

    # ---------- PRODUCT ADD ----------
    try:

        user.setdefault("product_codes", {})
        user.setdefault("products", [])

        parts = text.split()

        # ---------- YANGI TOVAR ----------
        # 12345 Sut
        if len(parts) == 2 and "-" not in parts[1]:

            code = parts[0]
            name = parts[1]

            user["product_codes"][code] = name

            save()

            await update.message.reply_text(
                f"✅ Saqlandi\n\n"
                f"Kod: {code}\n"
                f"Nomi: {name}",
                reply_markup=back_menu
            )
            return

        # ---------- SROK QO‘SHISH ----------
        # 12345 2026-05-20
        if len(parts) == 2 and "-" in parts[1]:

            code = parts[0]
            date_str = parts[1]

            if code not in user["product_codes"]:

                await update.message.reply_text(
                    "❌ Bu kod bazada yo‘q",
                    reply_markup=back_menu
                )
                return

            name = user["product_codes"][code]

            user["products"].append({
                "code": code,
                "name": name,
                "expire": date_str
            })

            save()

            await update.message.reply_text(
                f"✅ Qo‘shildi\n\n"
                f"{name}\n"
                f"Srok: {date_str}",
                reply_markup=back_menu
            )
            return

    except:
        pass

# ---------- PHOTO ----------
async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = str(update.effective_user.id)
    user = data[user_id]

    if "last_place" not in user:

        await update.message.reply_text(
            "Avval joy tanlang!"
        )
        return

    user["clean"] = user.get("clean", 0) + 1

    caption = (
        f"{user['name']} "
        f"{user['surname']} - "
        f"{user['last_place']}"
    )

    # ADMIN GA XABAR
    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"📸 {caption}"
    )

    # TOPSHIRIQ BAJARILDI
    if user.get("tasks"):

        task = user["tasks"].pop(0)

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=f"✅ {user['name']} bajardi:\n{task}"
        )

    save()

    await update.message.reply_text(
        "Qabul qilindi ✅",
        reply_markup=main_keyboard
    )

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

        await update.message.reply_text(
            "Yuborildi ✅"
        )

    except:

        await update.message.reply_text(
            "Format:\n/task user_id text"
        )

# ---------- MAIN ----------
def main():

    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("task", give_task)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle
        )
    )

    app.add_handler(
        MessageHandler(
            filters.PHOTO,
            photo
        )
    )

    print("PRO BOT ISHLAYAPTI 🔥")

    app.run_polling()

if __name__ == "__main__":
    main()
