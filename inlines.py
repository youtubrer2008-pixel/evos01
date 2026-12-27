from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

import methods
from database import Database
import globals

db = Database("categories.db")

NUMBER_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]


# ---------------------------------------------------------------
# Yordamchi funksiyalar
# ---------------------------------------------------------------
def make_back_button(category_id):
    """category_id kategoriyasi uchun to'g'ri Back tugmasini qaytaradi."""
    clicked_btn = db.get_category_parent(category_id)

    if clicked_btn and clicked_btn['parent_id']:
        data = f"category_back_{clicked_btn['parent_id']}"
    else:
        data = "category_back"

    return [InlineKeyboardButton(text="Back", callback_data=data)]


async def send_product_card(query, db_user, product):
    """Mahsulot kartochkasi: rasm, narx, tavsif va 1-9 tugmalari."""
    lang_id = db_user['lang_id']
    lang_code = globals.LANGUAGE_CODE[lang_id]
    product_id = product['id']

    caption = (
        f"{globals.TEXT_PRODUCT_PRICE[lang_id]} {product['price']}"
        f"\n{globals.TEXT_PRODUCT_DESC[lang_id]}{product[f'description_{lang_code}']}"
    )

    buttons = [
        [
            InlineKeyboardButton(
                text=NUMBER_EMOJIS[row * 3 + col],
                callback_data=f"category_product_{product_id}_{row * 3 + col + 1}"
            )
            for col in range(3)
        ]
        for row in range(3)
    ]
    buttons.append([
        InlineKeyboardButton(
            text="Back",
            callback_data=f"category_product_back_{product['category_id']}"
        )
    ])

    await query.message.reply_photo(
        photo=open(product['image'], "rb"),
        caption=caption,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )


def build_cart_text(carts, lang_id, header):
    """Savat matni va umumiy narxni yig'adi."""
    lang_code = globals.LANGUAGE_CODE[lang_id]
    text = f"{header}:\n\n"
    total_price = 0

    for cart, val in carts.items():
        product = db.get_product_for_cart(int(cart))
        text += f"{val} x {product[f'cat_name_{lang_code}']} {product[f'name_{lang_code}']}\n"
        total_price += product['price'] * val

    text += f"\n{globals.ALL[lang_id]}: {total_price}"
    return text


# ---------------------------------------------------------------
# Asosiy handler
# ---------------------------------------------------------------
async def inline_handler(update, context):
    query = update.callback_query
    data_sp = str(query.data).split("_")
    db_user = db.get_user_by_chat_id(query.message.chat_id)
    lang_id = db_user["lang_id"]

    if data_sp[0] == "category":

        # ---------------- category_product_... ----------------
        if data_sp[1] == "product":

            # Mahsulot kartochkasidan Back bosilganda
            if data_sp[2] == "back":
                await query.message.delete()

                category_id = int(data_sp[3])
                products = db.get_products_by_category(category_id=category_id)
                clicked_btn = db.get_category_parent(category_id)

                if len(products) == 1 and clicked_btn and clicked_btn['parent_id']:
                    # Kategoriyada bitta mahsulot bo'lgan: bir pog'ona yuqoriga qaytamiz,
                    # aks holda yana o'sha mahsulot ochilib, aylanib qolardi.
                    parent_id = clicked_btn['parent_id']
                    categories = db.get_categories_by_parent(parent_id=parent_id)
                    buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)
                    buttons.append(make_back_button(parent_id))
                else:
                    buttons = methods.send_product_buttons(products=products, lang_id=lang_id)
                    buttons.append(make_back_button(category_id))

                await query.message.reply_text(
                    text=globals.TEXT_ORDER[lang_id],
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                )

            # Savatga qo'shish: category_product_<id>_<soni>
            elif len(data_sp) == 4:
                await query.message.delete()

                carts = context.user_data.get("carts", {})
                carts[f"{data_sp[2]}"] = carts.get(f"{data_sp[2]}", 0) + int(data_sp[3])
                context.user_data["carts"] = carts

                categories = db.get_categories_by_parent()
                buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

                text = build_cart_text(carts, lang_id, header=globals.AT_KORZINKA[lang_id])
                buttons.append([
                    InlineKeyboardButton(text=f"{globals.BTN_KORZINKA[lang_id]}", callback_data="cart")
                ])

                await query.message.reply_text(
                    text=text,
                    reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
                )

            # Mahsulotni ochish: category_product_<id>
            else:
                product = db.get_product_by_id(int(data_sp[2]))
                await query.message.delete()
                await send_product_card(query, db_user, product)

        # ---------------- category_back[_<parent_id>] ----------------
        elif data_sp[1] == "back":
            if len(data_sp) == 3:
                parent_id = int(data_sp[2])
            else:
                parent_id = None

            categories = db.get_categories_by_parent(parent_id=parent_id)
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

            if parent_id:
                buttons.append(make_back_button(parent_id))

            await query.message.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

        # ---------------- category_<id> ----------------
        else:
            category_id = int(data_sp[1])
            categories = db.get_categories_by_parent(parent_id=category_id)

            if categories:
                buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)
            else:
                products = db.get_products_by_category(category_id=category_id)

                # YANGI: kategoriyada faqat bitta mahsulot bo'lsa,
                # ro'yxat ko'rsatmasdan to'g'ridan-to'g'ri kartochkani ochamiz.
                if len(products) == 1:
                    await query.message.delete()
                    await send_product_card(query, db_user, products[0])
                    return

                buttons = methods.send_product_buttons(products=products, lang_id=lang_id)

            buttons.append(make_back_button(category_id))

            await query.message.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

    # ---------------- cart ----------------
    elif data_sp[0] == "cart":
        if len(data_sp) == 2 and data_sp[1] == "clear":
            context.user_data.pop("carts", None)
            categories = db.get_categories_by_parent()
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

            await context.bot.send_message(
                chat_id=update.callback_query.message.chat_id,
                text=globals.TEXT_ORDER[lang_id],
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

        elif len(data_sp) == 2 and data_sp[1] == "back":
            categories = db.get_categories_by_parent()
            buttons = methods.send_category_buttons(categories=categories, lang_id=lang_id)

            carts = context.user_data.get("carts", {})
            if carts:
                text = build_cart_text(carts, lang_id, header=globals.BTN_KORZINKA[lang_id])
                context.user_data['cart_text'] = text

                buttons.append([
                    InlineKeyboardButton(text=f"{globals.BTN_KORZINKA[lang_id]}", callback_data="cart")
                ])
            else:
                text = globals.TEXT_ORDER[lang_id]

            await query.message.edit_text(
                text=text,
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

        else:
            buttons = [
                [
                    InlineKeyboardButton(text="Buyurtma berish", callback_data="order"),
                    InlineKeyboardButton(text="Savatchani bo'shatish", callback_data="cart_clear")
                ],
                [InlineKeyboardButton(text="Orqaga", callback_data="cart_back")],
            ]
            await query.message.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
            )

    # ---------------- order ----------------
    elif data_sp[0] == "order":
        if len(data_sp) > 1 and data_sp[1] == "payment":
            context.user_data['payment_type'] = int(data_sp[2])
            await query.message.delete()
            await query.message.reply_text(
                text=globals.SEND_LOCATION[lang_id],
                reply_markup=ReplyKeyboardMarkup(
                    [[KeyboardButton(text=globals.SEND_LOCATION[lang_id], request_location=True)]],
                    resize_keyboard=True
                )
            )
        else:
            await query.message.edit_reply_markup(
                reply_markup=InlineKeyboardMarkup(
                    [[
                        InlineKeyboardButton(text="Naqd pul", callback_data="order_payment_1"),
                        InlineKeyboardButton(text="Karta", callback_data="order_payment_2"),
                    ]]
                )
            )