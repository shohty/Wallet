import re
import altair as alt
import streamlit as st
import pandas as pd
from datetime import date
from database import ( init_db, add_expense, get_expenses, update_expense, delete_expense, get_categories, add_category, WALLETS,
)
from period import billing_month, billing_period, calendar_period, recent_months
from settlement import BENEFICIARIES, BOTH, PEOPLE, owed_to_shared, settle
from trends import monthly_totals

init_db()
categories = get_categories()

st.set_page_config(page_title="Eriko & Shohta Wallet", page_icon="🤑", layout="wide")
st.title("Eriko & Shohta Wallet")


FOR_HELP = "Both: split in half. A name: that person's own spending."


def escape_markdown(text: str) -> str:
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~$:])", r"\\\1", text)


@st.dialog("Edit payment")
def edit_expense_dialog(expense: dict):
    with st.form("edit_expense"):
        exp_date = st.date_input("Date", value=date.fromisoformat(expense["date"]))
        amount = st.number_input("Amount", min_value=1, step=100, value=int(expense["amount"]))
        category = st.selectbox("Category", categories, index=categories.index(expense["category"]))
        wallet = st.selectbox("Wallet", WALLETS, index=WALLETS.index(expense["wallet"]))
        beneficiary = st.selectbox("For", BENEFICIARIES, index=BENEFICIARIES.index(expense["beneficiary"]), help=FOR_HELP)
        memo = st.text_input("Comments", value=expense["memo"] or "")
        if st.form_submit_button("Save", use_container_width=True):
            update_expense(int(expense["id"]), str(exp_date), int(amount), category, wallet, beneficiary, memo)
            st.rerun()
    if st.button("Delete", icon=":material/delete:", use_container_width=True):
        delete_expense(int(expense["id"]))
        st.rerun()

# ── サイドバー：月選択 & 支出追加 ──────────────────────────────────────
with st.sidebar:
   st.header("Select Month")
   today = date.today()
   use_billing = st.toggle("Credit card period", value=True)
   # Default to the bill that today's spending goes on
   default_year, default_month = billing_month(today) if use_billing else (today.year, today.month)
   year = st.number_input("Year", min_value=2025, max_value=2100, value=default_year)
   month = st.selectbox("Month", list(range(1, 13)), index=default_month - 1)

   get_period = billing_period if use_billing else calendar_period
   start, end = get_period(int(year), int(month))
   st.caption(f"{start:%Y/%m/%d} – {end:%Y/%m/%d}")
   st.divider()
   st.header("Add payments")
   with st.form("add_expense", clear_on_submit=True):
        exp_date = st.date_input("Date", value=today)
        amount = st.number_input("Amount", min_value=1, step=100)
        category = st.selectbox("Category", categories)
        wallet = st.selectbox("Wallet", WALLETS)
        beneficiary = st.selectbox("For", BENEFICIARIES, help=FOR_HELP)
        memo = st.text_input("Comments")
        submitted = st.form_submit_button("Add", use_container_width=True)
        if submitted:
            add_expense(str(exp_date), int(amount), category, wallet, beneficiary, memo)
            st.success("Successfully added")
            st.rerun()
   with st.expander("Add a category"):
        with st.form("add_category", clear_on_submit=True):
            new_category = st.text_input("Name").strip()
            if st.form_submit_button("Add category", use_container_width=True):
                if not new_category:
                    st.warning("Enter a name")
                elif add_category(new_category):
                    st.rerun()
                else:
                    st.warning(f"'{new_category}' already exists")

# ── メイン：集計表示 ────────────────────────────────────────────────────
expenses = get_expenses(str(start), str(end))

if not expenses:
    st.info(f"No data for {year}.{month}. Add them from the side bar.")
    st.stop()

df = pd.DataFrame(expenses)
df["amount"] = df["amount"].astype(int)
df["memo"] = df["memo"].fillna("")


def show_totals(data: pd.DataFrame, column: str, label: str):
    totals = (
        data.groupby(column)["amount"]
        .sum()
        .reset_index()
        .rename(columns={column: label, "amount": "Amount"})
        .sort_values("Amount", ascending=False)
    )
    totals["Amount"] = totals["Amount"].apply(lambda x: f"¥{x:,.0f}")
    st.dataframe(totals, use_container_width=True, hide_index=True)


def show_expense_list(data: pd.DataFrame):
    # Horizontal containers stay on one line on phones, where st.columns would stack.
    # Without nowrap, a long comment pushes the amount onto the next line
    st.html("""<style>
        [class*="st-key-row_"] { flex-wrap: nowrap; padding: 0.5rem 0.75rem; }
        [class*="st-key-row_"] > :first-child { min-width: 0; overflow-wrap: anywhere; }
        [class*="st-key-row_"] > :not(:first-child) { flex-shrink: 0; }
    </style>""")
    for _, row in data.iterrows():
        title = escape_markdown(row["memo"] or row["category"])
        details = [row["date"][5:].replace("-", "/"), row["wallet"]]
        if row["memo"]:
            details.insert(1, row["category"])
        details = escape_markdown(" · ".join(details))
        with st.container(key=f"row_{row['id']}", horizontal=True, vertical_alignment="center", border=True):
            st.markdown(f"**{title}**  \n:small[:gray[{details}]]", width="stretch")
            st.markdown(f"**¥{row['amount']:,}**", width="content")
            if st.button("", icon=":material/edit:", key=f"edit_{row['id']}", help="Edit or delete", type="tertiary"):
                edit_expense_dialog(row.to_dict())


shared_df = df[df["beneficiary"] == BOTH]
shared_tab, *person_tabs, trend_tab = st.tabs(["Shared", *PEOPLE, "Trends"])

# ── 共用タブ：折半する支出と精算 ────────────────────────────────────────
with shared_tab:
    payer, receiver, yen = settle(expenses)
    if yen:
        st.info(f"**{payer} → {receiver}: ¥{yen:,}** to even out this period")
    else:
        st.success("Even: nothing to settle for this period")
    for person in PEOPLE:
        to_return = owed_to_shared(expenses, person)
        if to_return:
            st.warning(f"{person} → Shared wallet: ¥{to_return:,} (personal spending)")

    st.metric("In total", f"¥{shared_df['amount'].sum():,}")
    if shared_df.empty:
        st.caption("No shared expenses in this period.")
    else:
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("By Categories")
            show_totals(shared_df, "category", "Category")
        with col2:
            st.subheader("By wallets")
            show_totals(shared_df, "wallet", "Wallet")
        st.divider()
        st.subheader(f"{year}.{month}　expense list")
        show_expense_list(shared_df)

# ── 個人タブ：個人の支出 + 共用分の半額 ─────────────────────────────────
for person, tab in zip(PEOPLE, person_tabs):
    with tab:
        personal_df = df[df["beneficiary"] == person]
        half_df = shared_df.assign(amount=shared_df["amount"] / 2)
        personal, half = personal_df["amount"].sum(), half_df["amount"].sum()

        st.metric(f"{person}'s spending", f"¥{personal + half:,.0f}")
        st.caption(f"Personal ¥{personal:,} + half of shared ¥{half:,.0f}")
        st.subheader("By Categories")
        show_totals(pd.concat([personal_df, half_df]), "category", "Category")
        st.divider()
        st.subheader(f"{year}.{month}　personal list")
        if personal_df.empty:
            st.caption("No personal expenses in this period.")
        else:
            show_expense_list(personal_df)

# ── 推移タブ：カテゴリごとの月次推移 ────────────────────────────────────
TREND_MONTHS = 12
ALL_CATEGORIES = "All categories"

with trend_tab:
    view = st.radio("Whose spending", ["Shared", *PEOPLE], horizontal=True)
    selected = st.selectbox("Category", [ALL_CATEGORIES, *categories], key="trend_category")

    # Up to 12 months, ending at the month selected in the sidebar
    months = recent_months(int(year), int(month), TREND_MONTHS)
    first_day, _ = get_period(*months[0])
    month_of = billing_month if use_billing else lambda d: (d.year, d.month)
    table = monthly_totals(
        get_expenses(str(first_day), str(end)),
        months,
        month_of,
        person=None if view == "Shared" else view,
    )

    if table.empty:
        st.caption("No expenses in these months.")
    else:
        # A category that was never used has no column yet
        series = table.sum(axis=1) if selected == ALL_CATEGORIES else table.get(selected, table.sum(axis=1) * 0)
        chart_df = series.rename("Amount").rename_axis("Month").reset_index()
        chart = (
            alt.Chart(chart_df)
            .mark_bar(size=24, cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("Month:N", title=None, sort=None, axis=alt.Axis(labelAngle=0, labelOverlap=True)),
                y=alt.Y("Amount:Q", title=None, axis=alt.Axis(format=",.0f", tickCount=5)),
                tooltip=["Month:N", alt.Tooltip("Amount:Q", format=",.0f", title="Amount (¥)")],
            )
        )
        st.subheader(f"{selected} by month (¥)")
        st.altair_chart(chart, use_container_width=True)

        # Categories as rows and the newest month first, so it reads well on phones
        by_category = table.T[table.index[::-1]]
        by_category = by_category.sort_values(by_category.columns[0], ascending=False)
        by_category.loc["Total"] = by_category.sum()
        st.dataframe(by_category.map(lambda x: f"¥{x:,.0f}"), use_container_width=True)
