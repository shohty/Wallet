import sqlite3
from datetime import date
from pathlib import Path

DB_PATH = Path(__file__).parent / "wallet.db"

CATEGORIES = ["Food", "Fixed costs", "Entertainment", "Daily necessities", "Medical", "Transportation", "Dining out", "Others"]
WALLETS = ["Shohta", "Eriko", "Shared"]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount INTEGER NOT NULL,
                category TEXT NOT NULL,
                wallet TEXT NOT NULL,
                memo TEXT
            )
        """)


def add_expense(date: str, amount: int, category: str, wallet: str, memo: str = ""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO expenses (date, amount, category, wallet, memo) VALUES (?, ?, ?, ?, ?)",
            (date, amount, category, wallet, memo),
        )


def get_expenses(year: int, month: int) -> list[dict]:
    month_str = f"{year}-{month:02d}"
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM expenses WHERE date LIKE ? ORDER BY date DESC",
            (f"{month_str}%",),
        ).fetchall()
    return [dict(r) for r in rows]


def delete_expense(expense_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
