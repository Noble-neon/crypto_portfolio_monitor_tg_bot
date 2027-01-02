import sqlite3
import time
from contextlib import closing

db_path = 'bot.db'

def create_table_users():
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT
        )
        """)

def add_user(tg_id: int, username: str):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (telegram_id, username) VALUES (?, ?)",
            (tg_id, username),
        )

def print_all_users():
    with closing(sqlite3.connect(db_path)) as conn:
        print(conn.execute("SELECT * FROM users").fetchall())

def create_table_holdings():
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS holdings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL REFERENCES users(telegram_id) ON DELETE CASCADE,
            coin_id TEXT NOT NULL,
            ticker TEXT NOT NULL,
            amount REAL NOT NULL,
            price REAL NOT NULL
            )
            """)

def add_asset(tg_id, coin_id, ticker, amount, price):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        INSERT INTO holdings(telegram_id, coin_id, ticker, amount, price) VALUES (?,?,?,?,?)""",
                     (tg_id, coin_id, ticker, amount, price),
                     )

def create_table_prices():
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            coin_id TEXT PRIMARY KEY,
            price REAL NOT NULL,
            fetched_at REAL NOT NULL
        )""")


def read_price_sql(coin_id, max_age=60):
    with closing(sqlite3.connect(db_path)) as conn:
        row = conn.execute(
            "SELECT price FROM prices WHERE coin_id = ? AND fetched_at >= ?",
            (coin_id, time.time() - max_age), # the oldest timestamp it will accept
        ).fetchone()
    return row[0] if row is not None else None # if it returns 0 it will still return

def save_price_sql(coin_id, price):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        INSERT INTO prices (coin_id, price, fetched_at) VALUES (?, ?, ?)
        ON CONFLICT(coin_id) DO UPDATE SET
            price = excluded.price, fetched_at = excluded.fetched_at
        """, (coin_id, price, time.time()))


def update_price_sql(coin_id, price):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        cur = conn.execute(
        "UPDATE prices SET price = ?  WHERE coin_id = ?",
        (price, coin_id),
    )
    return cur.rowcount

def get_positions_sql(user_id):
    with closing(sqlite3.connect(db_path)) as conn:
        return conn.execute(
            "SELECT id, coin_id, ticker, amount, price FROM holdings WHERE telegram_id = ?",
            (user_id,),
        ).fetchall()


def delete_position_sql(call, buy_id):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        deleted = conn.execute(
            "DELETE FROM holdings WHERE id = ? AND telegram_id = ?",
            (buy_id, call.from_user.id),
        ).rowcount
        return deleted

def get_distinct_coin_ids() -> list[str]:
    with closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute("SELECT DISTINCT coin_id FROM holdings").fetchall()
    return [row[0] for row in rows]

def create_table_alerts():
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            telegram_id INTEGER PRIMARY KEY,
            baseline REAL,
            last_report TEXT
        )""")

def enable_alerts(user_id):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO alerts (telegram_id) VALUES (?)", (user_id,))

def disable_alerts(user_id):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("DELETE FROM alerts WHERE telegram_id = ?", (user_id,))

def reset_baseline(user_id):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("UPDATE alerts SET baseline = NULL WHERE telegram_id = ?", (user_id,))

def get_alert_users():
    with closing(sqlite3.connect(db_path)) as conn:
        return conn.execute("SELECT telegram_id, baseline, last_report FROM alerts").fetchall()

def set_baseline(user_id, pct):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("UPDATE alerts SET baseline = ? WHERE telegram_id = ?", (pct, user_id))
def set_last_report(user_id, date):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("UPDATE alerts SET last_report = ? WHERE telegram_id = ?", (date, user_id))