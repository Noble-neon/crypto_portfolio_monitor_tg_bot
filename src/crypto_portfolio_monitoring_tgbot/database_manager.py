import sqlite3
from contextlib import closing

db_path = 'bot.db'
connection = sqlite3.connect(db_path)
cursor = connection.cursor()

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
            asset TEXT NOT NULL,
            amount REAL NOT NULL,
            price REAL NOT NULL
            )
            """)

def add_asset(tg_id, asset, amount, price):
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
        INSERT INTO assets(telegram_id, asset, amount, price) VALUES (?,?,?,?)""",
                     (tg_id, asset, amount, price),
                     )



