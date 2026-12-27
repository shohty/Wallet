from calendar import monthrange
from datetime import date

CLOSING_DAY = 7 # "December" covers 11/8 - 12/7

def billing_month(d: date) -> tuple[int, int]:
    """Return the (year, month) of the bill that a date belongs to."""
    if d.day <= CLOSING_DAY:
        return d.year, d.month
    # After the closing day, it goes on next month's bill
    return (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)


def billing_period(year: int, month: int) -> tuple[date, date]:
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    return date(prev_year, prev_month, CLOSING_DAY + 1), date(year, month, CLOSING_DAY)

def calendar_period(year: int, month: int) -> tuple[date, date]:
    return date(year, month, 1), date(year, month, monthrange(year, month)[1])


def recent_months(year: int, month: int, count: int) -> list[tuple[int, int]]:
    """Return `count` months ending at (year, month), oldest first."""
    last = year * 12 + month - 1
    return [(i // 12, i % 12 + 1) for i in range(last - count + 1, last + 1)]
