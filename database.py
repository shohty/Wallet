import psycopg2
import psycopg2.extras
import streamlit as st
# Initial categories
DEFAULT_CATEGORIES = ["Food", "Fixed costs", "Entertainment", "Daily necessities", "Medical", "Transportation", "Dining out", "Others"]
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
            cur.execute("""
                CREATE TABLE IF NOT EXISTS categories (
                    id SERIAL PRIMARY KEY,
                    name TEXT NOT NULL UNIQUE
                )
            """)
            # Seed the defaults on first run only
            cur.execute("SELECT EXISTS (SELECT 1 FROM categories)")
            if not cur.fetchone()[0]:
                cur.executemany(
                    "INSERT INTO categories (name) VALUES (%s) ON CONFLICT (name) DO NOTHING",
                    [(name,) for name in DEFAULT_CATEGORIES],
                )


def add_expense(date: str, amount: int, category: str, wallet: str, memo: str = ""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO expenses (date, amount, category, wallet, memo) VALUES (%s, %s, %s, %s, %s)",
                (date, amount, category, wallet, memo),
            )

def get_categories() -> list[str]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            # Keep "Others" at the bottom of the list
            cur.execute("SELECT name FROM categories ORDER BY (name = 'Others'), id")
            return [r[0] for r in cur.fetchall()]

def add_category(name: str) -> bool:
    """Return False if the category already exists."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO categories (name) VALUES (%s) ON CONFLICT (name) DO NOTHING",
                (name,),
            )
            return cur.rowcount == 1

def update_expense(expense_id: int, date: str, amount: int, category: str, wallet: str, memo: str = ""):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE expenses SET date = %s, amount = %s, category = %s, wallet = %s, memo = %s WHERE id = %s",
                (date, amount, category, wallet, memo, expense_id),
            )

def get_expenses(start: str, end: str) -> list[dict]:
    """Fetch expenses between two ISO dates, both inclusive."""
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM expenses WHERE date BETWEEN %s AND %s ORDER BY date DESC, id DESC",
                (start, end),
            )
            return [dict(r) for r in cur.fetchall()]

def delete_expense(expense_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
