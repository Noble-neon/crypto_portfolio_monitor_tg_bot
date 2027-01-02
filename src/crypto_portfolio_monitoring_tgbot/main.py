import os
from dotenv import load_dotenv
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import database_manager as db_m
import  html
from math import inf
import portfolio_calc
import formatting
import threading
import time
from datetime import datetime, timezone

load_dotenv()

import prices  # this is here because otherwise leds to an error sometimes

API_TOKEN = os.environ["API_TOKEN"]
bot = telebot.TeleBot(API_TOKEN)

db_m.create_table_users()
db_m.create_table_holdings()
db_m.create_table_prices()
db_m.create_table_alerts()


@bot.message_handler(commands=['help'])
def send_help(message):
    bot.reply_to(message, """ Crypto Portfolio Monitorer Bot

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

    db_m.reset_baseline(message.from_user.id) # adding new positions changes the baseline for alerts

@bot.message_handler(commands=["remove"])
def show_positions_for_remove_call(message):
    rows = db_m.get_positions_sql(message.from_user.id)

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
    if deleted != 0:
        db_m.reset_baseline(call.from_user.id)  # removing positions affects the baseline



@bot.message_handler(commands=["show"])
def show_positions(message):
    rows = db_m.get_positions_sql(message.from_user.id)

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

def build_report(user_id):
    # report text for one user, or None if prices are unavailable
    positions = db_m.get_positions_sql(user_id)
    if not positions:
        return "You have no positions."

    coin_ids = [coin_id for _, coin_id, *_ in positions] # distinct coin_id
    prices_dict = get_current_prices(coin_ids)
    if prices_dict is None:
        return None

    open_prices = {c: prices.get_open_price(c) for c in set(coin_ids)}
    result = portfolio_calc.calculate_pnls(positions, prices_dict) # res_pnls, total_cost, total_value, total_pnl, total_pct
    day = portfolio_calc.calculate_day_change(positions, prices_dict, open_prices) # day_pcts, change, total_pct

    return formatting.format_portfolio(*result, *day)


@bot.message_handler(commands=["now"])
def portfolio_now(message):
    text = build_report(message.from_user.id)
    if text is None:
        bot.reply_to(message, "Price service is unavailable, try again later.")
        return
    bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(commands=["alerts"])
def handle_alerts(message):
    args = message.text.split()[1:]
    user_id = message.from_user.id

    if args == ["on"]:
        db_m.enable_alerts(user_id)
        bot.reply_to(message, "Alerts are on.")
    elif args == ["off"]:
        db_m.disable_alerts(user_id)
        bot.reply_to(message, "Alerts are off.")
    else:
        bot.reply_to(message, "Usage: /alerts on or /alerts off")


THRESHOLD = 5  # in percentage points

def check_pnl(user_id, baseline):
    positions = db_m.get_positions_sql(user_id)
    if not positions:
        return

    coin_ids = [coin_id for _, coin_id, *_ in positions]
    prices_dict = get_current_prices(coin_ids)
    if prices_dict is None or any(c not in prices_dict for c in coin_ids):
        return   #  partial total triggers false alert

    total_pct = portfolio_calc.calculate_pnls(positions, prices_dict)[-1]
    print("check", user_id, "baseline:", baseline, "now:", total_pct)
    if baseline is None:
        db_m.set_baseline(user_id, total_pct)
    elif abs(total_pct - baseline) >= THRESHOLD:
        bot.send_message(user_id, f"Alert!: Total PnL moved: {baseline:+.2f}% → {total_pct:+.2f}%")
        db_m.set_baseline(user_id, total_pct)

def send_daily_reports(today):
    for user_id, _, last_report in db_m.get_alert_users():
        if last_report == today:
            continue
        try:
            if not db_m.get_positions_sql(user_id):
                continue
            text = build_report(user_id)
            if text is None:
                continue  # prices unavailable, retried on the next pass
            bot.send_message(user_id, " <b>DAILY REPORT</b>\n" + text, parse_mode="HTML")
            db_m.set_last_report(user_id, today)
        except Exception as e:
            print("Daily report failed for", user_id, e)



def alert_loop():
    minute = 0
    while True:
        if minute % 5 == 0: # wakes every 60s and only on every 5th one works, so every 5 minutes
            for user_id, baseline, _ in db_m.get_alert_users():
                try:
                    check_pnl(user_id, baseline)
                except Exception as e:
                    print("PnL check failed for", user_id, e)
        now = datetime.now(timezone.utc)
        if now.hour == 23 and now.minute >= 57: # a bit before midnight at utc for the user to see the change last day
            send_daily_reports(now.date().isoformat())    # this loop also send the reports
        minute += 1
        time.sleep(60)



threading.Thread(target=alert_loop, daemon=True).start() # deamon=True stops the thread if the bot stops
bot.infinity_polling()