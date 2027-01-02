import os
from dotenv import load_dotenv
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import database_manager as db_m
import  html
import prices
from math import inf
import portfolio_calc

load_dotenv()
API_TOKEN = os.environ["API_TOKEN"]
bot = telebot.TeleBot(API_TOKEN)

db_m.create_table_users()
db_m.create_table_holdings()
db_m.create_table_prices()

@bot.message_handler(commands=['help'])
def send_help(message):
    bot.reply_to(message, """ Crypto Portfolio Monitor

Commands:

/add TICKER AMOUNT PRICE   to add a coin to your portfolio

Example: /add BTC 0.5 60000 
Not sure of the ticker? Type a similar name and the bot will check it.
as an example, for BTC, you can type bitcoin, bitcon, btc, BTc and etc.

/remove TICKER - remove a coin from your portfolio

Example: /remove 
There will be buttons to remove the exact position

/show - list the coins in your portfolio, and exact prices

/now - see your current profit/loss for each position and total PNL

/help - show this message""")

@bot.message_handler(commands=["start"])
def handle_start(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "there"

    db_m.add_user(user_id, first_name)           #add to table

    bot.send_message(chat_id, f"""Welcome, {first_name}! This is crypto portfolio monitor bot /help for more,
                               Added you to database!""")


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

def get_current_prices(coin_ids):
    # returns {coin_id: usd_price}, or None if fetch fails
    cached = {coin_id: db_m.read_price_sql(coin_id) for coin_id in coin_ids}
    if None not in cached.values():
        return cached  # if everything is fresh no API call

    fresh = prices.get_prices(db_m.get_distinct_coin_ids())
    if fresh is None:
        return None

    for coin_id, price in fresh.items():
        db_m.save_price_sql(coin_id, price)
    return fresh


@bot.message_handler(commands=["now"])
def portfolio_now(message):
    positions = db_m.get_positions_sql(message) # a list of tuples, see the method'

    if not positions:
        bot.send_message(message.chat.id, "You have no positions.")
        return
    print('positions', positions)

    lines = ["<b>Positions and P&L </b>"]

    coin_ids = [coin_id for _, coin_id, *_ in positions]
    prices_dict = get_current_prices(coin_ids)

    if prices_dict is None:  # the request failed
        bot.reply_to(message, "Price service is unavailable, try again later.")
        return

    for coin_id, price in prices_dict.items():
        db_m.save_price_sql(coin_id, price)
    missing = False

    res_pnls, total_pnl = portfolio_calc.calculate_pnls(positions, prices_dict)
    for coin_id, ticker, amount, price_bought, price_now, pnl  in res_pnls:
        safe_asset = html.escape(str(ticker))

        if price_now is None:  # no price for this coin
            lines.append(f"<code>{safe_asset}</code>  {amount}  at {price_bought}  (price unavailable)")
            missing = True
            continue

        lines.append(f"<code>{safe_asset}</code>  {amount}  at {price_bought}        {pnl:+.2f}")

    note = " (excluding unavailable prices)" if missing else ""
    lines.append(f"TOTAL P&L: {total_pnl:+.2f}{note}")
    bot.send_message(message.chat.id, "\n".join(lines), parse_mode="HTML", )

bot.infinity_polling()