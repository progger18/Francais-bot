import sqlite3
from config import DB_NAME


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                fr_word TEXT NOT NULL,
                ru_word TEXT NOT NULL
            )
        """)


def add_card(user_id: int, fr_word: str, ru_word: str):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            "INSERT INTO cards (user_id, fr_word, ru_word) VALUES (?, ?, ?)",
            (user_id, fr_word.strip(), ru_word.strip())
        )


def delete_card(user_id: int, card_id: int) -> bool:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            "DELETE FROM cards WHERE user_id = ? AND id = ?",
            (user_id, card_id)
        )
        return cursor.rowcount > 0


def get_all_cards(user_id: int):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            "SELECT id, fr_word, ru_word FROM cards WHERE user_id = ? ORDER BY id",
            (user_id,)
        )
        return cursor.fetchall()


def get_random_cards(user_id: int, limit: int = 20):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.execute(
            "SELECT id, fr_word, ru_word FROM cards WHERE user_id = ? ORDER BY RANDOM() LIMIT ?",
            (user_id, limit)
        )
        return cursor.fetchall()
