import os

from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

import globals
import methods
from database import Database
from register import check, check_data_decorator
from messages import message_handler
from inlines import inline_handler


from config import TOKEN

db = Database("categories.db")


@check_data_decorator
async def start_handler(update, context):
    await check(update, context)


async def reset_handler(update, context):
    if update.effective_user.id != ADMIN_ID:
        return
    db.delete_user(update.effective_user.id)
    context.user_data.clear()
    await update.message.reply_text("Ma'lumotlar o'chirildi. Endi /start bosing.")


async def contact_handler(update, context):
    phone_number = update.message.contact.phone_number
    user = update.message.from_user
    db.update_user_data(user.id, "phone_number", phone_number)
    context.user_data.pop("reg_step", None)
    await check(update, context)


async def location_handler(update, context):
    db_user = db.get_user_by_chat_id(update.message.from_user.id)
    location = update.message.location
    payment_type = context.user_data.get("payment_type")
    carts = context.user_data.get("carts", {})

    if not carts:
        return

    # database.py dagi create_order location obyektini o'zi ochadi
    db.create_order(db_user['id'], carts, payment_type, location)

    lang_code = globals.LANGUAGE_CODE[db_user['lang_id']]
    text = "\n"
    total_price = 0
    for cart, val in carts.items():
        product = db.get_product_for_cart(int(cart))
        text += f"{val} x {product[f'cat_name_{lang_code}']} {product[f'name_{lang_code}']}\n"
        total_price += product['price'] * val

    text += f"\n{globals.ALL[db_user['lang_id']]}: {total_price} {globals.SUM[db_user['lang_id']]}"

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"<b>Yangi buyurtma:</b>\n\n"
             f"👤 <b>Ism-familiya:</b> {db_user['first_name']} {db_user['last_name']}\n"
             f"📞 <b>Telefon raqam:</b> {db_user['phone_number']}\n\n"
             f"📥 <b>Buyurtma:</b>\n{text}",
        parse_mode='HTML'
    )

    await context.bot.send_location(
        chat_id=ADMIN_ID,
        latitude=location.latitude,
        longitude=location.longitude
    )

    # buyurtma saqlangach savatni tozalaymiz
    context.user_data["carts"] = {}

    # methods.send_main_menu ham async bo'lishi kerak (await ishlatilgan)
    await methods.send_main_menu(context, update.message.from_user.id, db_user['lang_id'])


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler('start', start_handler))
    app.add_handler(CommandHandler('reset', reset_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    app.add_handler(MessageHandler(filters.CONTACT, contact_handler))
    app.add_handler(MessageHandler(filters.LOCATION, location_handler))
    app.add_handler(CallbackQueryHandler(inline_handler))

    app.run_polling()


if __name__ == '__main__':
    main()