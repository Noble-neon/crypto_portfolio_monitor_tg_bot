import os
from dotenv import load_dotenv
import telebot

load_dotenv()
API_TOKEN = os.environ["API_TOKEN"]

#!/usr/bin/python

# This is a simple echo bot using the decorator mechanism.
# It echoes any incoming text messages.

bot = telebot.TeleBot(API_TOKEN)


# Handle '/start' and '/help'
@bot.message_handler(commands=['help'])
def send_welcome(message):
    bot.reply_to(message, """\
Hi there, I am EchoBot.
I am here to echo your kind words back to you. Just say anything nice and I'll say the exact same thing to you!\
""")

@bot.message_handler(commands=["start"])
def handle_start(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "there"

    # Plain message to the chat
    bot.send_message(chat_id, f"Welcome, {first_name}! Your user ID is {user_id}.")


@bot.message_handler(content_types=["text"])
def handle_text(message):
    # Quote the user's original message
    bot.reply_to(message, f"You wrote: {message.text}")

    # Safer formatting with HTML instead of Markdown
    html_text = (
        f"<b>User:</b> {message.from_user.first_name}\n"
        f"<b>Type:</b> <code>{message.content_type}</code>"
    )
    bot.send_message(message.chat.id, html_text, parse_mode="HTML")

bot.infinity_polling()