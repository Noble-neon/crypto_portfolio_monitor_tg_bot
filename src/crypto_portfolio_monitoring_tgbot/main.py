import os
from dotenv import load_dotenv
import telebot
import sqlite3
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