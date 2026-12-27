from datetime import date
from typing import Callable

import pandas as pd

from settlement import BOTH


def monthly_totals(
    expenses: list[dict],
    months: list[tuple[int, int]],
    month_of: Callable[[date], tuple[int, int]],
    person: str | None = None,
) -> pd.DataFrame:
    """Return a month x category table of amounts.

    Without a person, only shared expenses count. With a person, it is their own
    spending plus half of the shared expenses, same as the personal tabs.
    """
    rows = []
    for e in expenses:
        if e["beneficiary"] == BOTH:
            amount = e["amount"] / 2 if person else e["amount"]
        elif e["beneficiary"] == person:
            amount = e["amount"]
        else:
            continue
        year, month = month_of(date.fromisoformat(e["date"]))
        rows.append({"month": f"{year}.{month:02d}", "category": e["category"], "amount": amount})
    if not rows:
        return pd.DataFrame()

    table = pd.DataFrame(rows).pivot_table(index="month", columns="category", values="amount", aggfunc="sum")
    # Months without spending show as 0, but skip the empty ones before the first record
    labels = [f"{y}.{m:02d}" for y, m in months]
    return table.reindex(labels[labels.index(table.index.min()):]).fillna(0)
