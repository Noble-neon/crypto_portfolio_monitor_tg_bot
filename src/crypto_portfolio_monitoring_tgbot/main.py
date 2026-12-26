import os
from asyncio import print_call_graph

from dotenv import load_dotenv
import telebot

import database_manager as db_m

load_dotenv()
API_TOKEN = os.environ["API_TOKEN"]
bot = telebot.TeleBot(API_TOKEN)

db_m.create_table_users()
db_m.create_table_holdings()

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

    except ValueError:
        bot.reply_to(message, "Usage: /add <asset> <amount> <price>")
        return

    db_m.add_asset(message.from_user.id, asset.upper(), amount, price)
    bot.reply_to(message, f"Added {amount} {asset.upper()} at {price}")



@bot.message_handler(commands=["remove"])
def handle_remove(message):
    try:
        txt =  message.text.split()
        asset = txt[1]
        amount = txt[2]

        try:
            price = txt[3]
            price = float(price)
        except IndexError:
            price = None

        amount = float(amount)
    except ValueError:
        bot.reply_to(message, "Usage: /remove <asset> <amount> <price>")
        return
    db_m.remove_asset(message.from_user.id, asset.upper(), amount)
    bot.reply_to(message, f"Removed {amount} {asset.upper()} at {price} from portfolio")

db_m.print_all_users()
bot.infinity_polling()
"""@bot.message_handler(content_types=["text"])
def handle_text(message):
    # Quote the user's original message
    bot.reply_to(message, f"You wrote: {message.text}")

    # Safer formatting with HTML instead of Markdown
    html_text = (
        f"<b>User:</b> {message.from_user.first_name}\n"
        f"<b>Type:</b> <code>{message.content_type}</code>"
    )
    bot.send_message(message.chat.id, html_text, parse_mode="HTML")"""