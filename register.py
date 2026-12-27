"""
Registration handlers va decorator
Foydalanuvchi ro'yxatdan o'tish jarayonini boshqaradi
"""

from telegram import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import ContextTypes
from database import Database
from methods import send_main_menu
import globals

db = Database("categories.db")


async def check(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Registration bosqichlarini boshqaradi"""

    # ✅ Error handling qo'shildi
    try:
        db_user = db.get_user_by_chat_id(update.effective_user.id)
    except Exception as e:
        print(f"❌ DB xatosi: {e}")
        return

    if not db_user:
        return

    # ✅ Bosqich har safar bazadagi birinchi to'ldirilmagan maydondan aniqlanadi
    if not db_user["lang_id"]:
        step = "lang"
    elif not db_user["first_name"]:
        step = "first_name"
    elif not db_user["last_name"]:
        step = "last_name"
    elif not db_user["phone_number"]:
        step = "phone_number"
    else:
        step = None

    context.user_data["reg_step"] = step

    if step == "lang":
        buttons = [
            [
                KeyboardButton(text=globals.BTN_LANG_UZ),
                KeyboardButton(text=globals.BTN_LANG_RU),
                KeyboardButton(text=globals.BTN_LANG_UN)
            ]
        ]
        await update.message.reply_text(
            text=globals.CHOOSE_LANG,
            reply_markup=ReplyKeyboardMarkup(
                keyboard=buttons,
                resize_keyboard=True,
                one_time_keyboard=True
            )
        )

    elif step == "first_name":
        await update.message.reply_text(
            text=globals.TEXT_ENTER_FIRST_NAME[db_user['lang_id']],
            reply_markup=ReplyKeyboardRemove()
        )

    elif step == "last_name":
        await update.message.reply_text(
            text=globals.TEXT_ENTER_LAST_NAME[db_user['lang_id']],
            reply_markup=ReplyKeyboardRemove()
        )

    elif step == "phone_number":
        buttons = [
            [KeyboardButton(
                text=globals.BTN_SEND_CONTACT[db_user['lang_id']],
                request_contact=True
            )]
        ]
        await update.message.reply_text(
            text=globals.TEXT_ENTER_CONTACT[db_user['lang_id']],
            reply_markup=ReplyKeyboardMarkup(
                keyboard=buttons,
                resize_keyboard=True,
                one_time_keyboard=True
            )
        )

    else:
        # ✅ Registration tugadi - Menu ko'rsatish
        await send_main_menu(context, update.effective_chat.id, db_user['lang_id'])
        context.user_data["state"] = globals.STATES["menu"]
        context.user_data.pop("reg_step", None)


def check_data_decorator(func):
    """
    Decorator: Har xabar handler-ga tushgunga qadam qo'yadi.
    Registration jarayonini boshqaradi.
    """

    async def inner(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id

        # ✅ DB-dan bir marta olinadi
        try:
            db_user = db.get_user_by_chat_id(user_id)
        except Exception as e:
            print(f"❌ DB xatosi: {e}")
            return False

        # ============ YANGI FOYDALANUVCHI ============
        if not db_user:
            try:
                db.create_user(user_id)
                context.user_data["state"] = globals.STATES["reg"]
                context.user_data["reg_step"] = "lang"
                await check(update, context)
                return False
            except Exception as e:
                print(f"❌ User yaratishda xato: {e}")
                return False

        # ============ REGISTRATION DAVOMI (state = None) ============
        state = context.user_data.get("state")

        if state is None:
            # Registration biror bosqichda to'xtab qolgan bo'lishi mumkin
            if not db_user["lang_id"]:
                context.user_data["state"] = globals.STATES["reg"]
                context.user_data["reg_step"] = "lang"
                await check(update, context)
                return False

            elif not db_user["first_name"]:
                context.user_data["state"] = globals.STATES["reg"]
                context.user_data["reg_step"] = "first_name"
                await check(update, context)
                return False

            elif not db_user["last_name"]:
                context.user_data["state"] = globals.STATES["reg"]
                context.user_data["reg_step"] = "last_name"
                await check(update, context)
                return False

            elif not db_user["phone_number"]:
                context.user_data["state"] = globals.STATES["reg"]
                context.user_data["reg_step"] = "phone_number"
                await check(update, context)
                return False

            else:
                # ✅ HAMMASI TO'LDIRILGAN - MENU HOLATIGA
                context.user_data["state"] = globals.STATES["menu"]

        # ============ HANDLER CHAQIRISH ============
        return await func(update, context)

    return inner