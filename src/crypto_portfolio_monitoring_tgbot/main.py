import os
from dotenv import load_dotenv
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import database_manager as db_m
import  html
import prices
from math import inf

load_dotenv()
API_TOKEN = os.environ["API_TOKEN"]
bot = telebot.TeleBot(API_TOKEN)

db_m.create_table_users()
db_m.create_table_holdings()
db_m.create_table_prices()

# handle '/start' and '/help'
@bot.message_handler(commands=['help'])
def send_welcome(message):
    bot.reply_to(message, """text coming soon!""")

@bot.message_handler(commands=["start"])
def handle_start(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "there"

    db_m.add_user(user_id, first_name)           #add to table

    bot.send_message(chat_id, f"Welcome, {first_name}! Your user ID is {user_id}. Added you to database!")


@bot.message_handler(commands=["add"])
def handle_add(message):
    try:
        _, asset, amount, price = message.text.split()
        amount, price = float(amount), float(price)
        if not (0 < amount < inf and 0 < price < inf):
            bot.reply_to(message, "Invalid input")
            raise ValueError
    except ValueError:
        bot.reply_to(message, "Usage: /add <asset> <amount> <price>")
        return

    coins = prices.search_coins(asset)
    print(coins)

    if coins is None:   # the request failed
        bot.reply_to(message, "Price service is unavailable, try again in a minute.")
        return

    query = asset.lower()
    coin = next(
        (c for c in coins
         if query in (c["symbol"].lower(), c["name"].lower(), c["id"].lower())),
        None,
    )
    if coin is None:
        bot.reply_to(message, "No exact match, try the ticker (e.g. BTC).")
        return

    print(coin)
    db_m.add_asset(message.from_user.id, coin["id"], coin['symbol'].upper(), amount, price)
    bot.reply_to( message, f"Added {amount} {coin['name']} ({coin['symbol'].upper()}) at {price}", )


@bot.message_handler(commands=["remove"])
def show_positions_for_remove_call(message):
    rows = db_m.get_positions_sql(message)

    if not rows:
        bot.send_message(message.chat.id, "You have no positions.")
        return

    keyboard = InlineKeyboardMarkup()
    for buy_id, _, ticker, amount, price in rows:
        keyboard.add(InlineKeyboardButton(
            f"{ticker}: {amount}, {price}",
            callback_data=f'rm:{buy_id}',
        ))
    bot.send_message(message.chat.id, "Which one to remove?", reply_markup=keyboard)



@bot.callback_query_handler(func=lambda call: call.data.startswith('rm:'))
def remove_position(call):
    buy_id = int(call.data.split(":")[1])
    deleted = db_m.delete_position_sql(call, buy_id)

    bot.answer_callback_query(call.id)
    bot.edit_message_text(
        "Removed." if deleted else "That position no longer exists.",
        call.message.chat.id,
        call.message.message_id,
    )



@bot.message_handler(commands=["show"])
def show_positions(message):
    rows = db_m.get_positions_sql(message)

    if not rows:
        bot.send_message(message.chat.id, "You have no positions.")
        return

    lines = ["<b>Positions</b>"]

    for buy_id, asset, ticker, amount, price in rows:
        safe_asset = html.escape(str(ticker))
        lines.append(f"<code>{safe_asset}</code>  {amount}  at {price}")

    bot.send_message(message.chat.id, "\n".join(lines), parse_mode="HTML", )


bot.infinity_polling()