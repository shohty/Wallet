import streamlit as st
import pandas as pd
from datetime import date
from database import init_db, add_expense, get_expenses, delete_expense, CATEGORIES, WALLETS

init_db()

st.set_page_config(page_title="Eriko & Shohta Wallet", page_icon="🤑", layout="wide")
st.title("Eriko & Shohta Wallet")

# ── サイドバー：月選択 & 支出追加 ──────────────────────────────────────
with st.sidebar:
    st.header("Select Month")
    today = date.today()
    year = st.number_input("Year", min_value=2025, max_value=2100, value=today.year)
    month = st.selectbox("Month", list(range(1, 13)), index=today.month - 1)

    st.divider()
    st.header("Add payments")
    with st.form("add_expense", clear_on_submit=True):
        exp_date = st.date_input("Date", value=today)
        amount = st.number_input("Amount", min_value=1, step=100)
        category = st.selectbox("Category", CATEGORIES)
        wallet = st.selectbox("Wallet", WALLETS)
        memo = st.text_input("Comments")
        submitted = st.form_submit_button("Add", use_container_width=True)
        if submitted:
            add_expense(str(exp_date), int(amount), category, wallet, memo)
            st.success("Successfully added")
            st.rerun()

# ── メイン：集計表示 ────────────────────────────────────────────────────
expenses = get_expenses(int(year), int(month))

if not expenses:
    st.info(f"No data for {year}.{month}. Add them from the side bar.")
    st.stop()

df = pd.DataFrame(expenses)
df["amount"] = df["amount"].astype(int)

total = df["amount"].sum()
st.metric("In total", f"¥{total:,}")

col1, col2 = st.columns(2)

# カテゴリ別集計
with col1:
    st.subheader("By Categories")
    cat_df = (
        df.groupby("category")["amount"]
        .sum()
        .reset_index()
        .rename(columns={"category": "Category", "amount": "Amount"})
        .sort_values("Amount", ascending=False)
    )
    cat_df["Amount"] = cat_df["Amount"].apply(lambda x: f"¥{x:,}")
    st.dataframe(cat_df, use_container_width=True, hide_index=True)

# 財布別集計
with col2:
    st.subheader("By wallets")
    wallet_df = (
        df.groupby("wallet")["amount"]
        .sum()
        .reset_index()
        .rename(columns={"wallet": "Wallet", "amount": "Amount"})
        .sort_values("Amount", ascending=False)
    )
    wallet_df["Amount"] = wallet_df["Amount"].apply(lambda x: f"¥{x:,}")
    st.dataframe(wallet_df, use_container_width=True, hide_index=True)

# 明細一覧
st.divider()
st.subheader(f"{year}.{month}　expense list")

display_df = df[["date", "wallet", "category", "amount", "memo", "id"]].rename(
    columns={"date": "Date", "wallet": "Wallet", "category": "Category", "amount": "Amount", "memo": "Comments"}
)

for _, row in display_df.iterrows():
    with st.container():
        c1, c2, c3, c4, c5, c6 = st.columns([2, 1, 2, 2, 3, 1])
        c1.write(row["Date"])
        c2.write(row["Wallet"])
        c3.write(row["Category"])
        c4.write(f"¥{row['Amount']:,}")
        c5.write(row["Comments"] or "")
        if c6.button("Delete", key=f"del_{row['id']}"):
            delete_expense(int(row["id"]))
            st.rerun()
