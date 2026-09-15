import psycopg2
import psycopg2.extras
import streamlit as st

CATEGORIES = ["Food", "Fixed costs", "Entertainment", "Daily necessities", "Medical", "Transportation", "Dining out", "Others"]
WALLETS = ["Eriko", "Shohta", "Shared"]


def get_conn():
    return psycopg2.connect(st.secrets["DATABASE_URL"])


def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id SERIAL PRIMARY KEY,
                    date TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    wallet TEXT NOT NULL,
                    memo TEXT
                )
            """)


def add_expense(date: str, amount: int, category: str, wallet: str, memo: str = ""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO expenses (date, amount, category, wallet, memo) VALUES (%s, %s, %s, %s, %s)",
                (date, amount, category, wallet, memo),
            )


def update_expense(expense_id: int, date: str, amount: int, category: str, wallet: str, memo: str = ""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE expenses SET date = %s, amount = %s, category = %s, wallet = %s, memo = %s WHERE id = %s",
                (date, amount, category, wallet, memo, expense_id),
            )


def get_expenses(year: int, month: int) -> list[dict]:
    month_str = f"{year}-{month:02d}"
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM expenses WHERE date LIKE %s ORDER BY date DESC",
                (f"{month_str}%",),
            )
            return [dict(r) for r in cur.fetchall()]


def delete_expense(expense_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
