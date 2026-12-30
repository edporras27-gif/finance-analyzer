"""The numbers behind the dashboard. Spending is shown as a positive number."""
from pathlib import Path

import pandas as pd

CONFIG = Path(__file__).parent.parent / "config"
FIXED = ["Housing", "Utilities", "Insurance", "Subscriptions"]  # bills, left out of the control chart
D4_MEDIAN = 3.145  # control limit factor for the median moving range of pairs


def spending(table):
    """Everything spent, net of refunds. Transfers and income are not spending."""
    rows = table[~table.is_transfer & (table.category != "Income") & table.amount.notna()]
    return rows.assign(spent=-rows.amount, month=rows.date.dt.to_period("M"))


def monthly(table):
    """Income, spending, savings rate and money sent to savings or Schwab, per month."""
    month = table.date.dt.to_period("M")
    income = table[table.category == "Income"].groupby(month).amount.sum()
    spent = spending(table).groupby("month").spent.sum()
    # Count each move once, where it leaves checking.
    moved = table[table.merchant.isin(["Savings transfer", "Schwab contribution"]) & (table.amount < 0)]
    out = pd.DataFrame({"income": income, "spent": spent,
                        "set_aside": -moved.groupby(month).amount.sum()}).fillna(0.0)
    out["savings_rate"] = ((out.income - out.spent) / out.income).where(out.income > 0)
    return out


def budget(table, month, path=CONFIG / "budget.csv"):
    plan = pd.read_csv(path).set_index("category").monthly_budget
    rows = spending(table)
    actual = rows[rows.month == month].groupby("category").spent.sum()
    out = pd.DataFrame({"budget": plan, "actual": actual}).fillna(0.0)
    out["left"] = out.budget - out.actual
    return out.sort_values("actual", ascending=False)


def pareto(table):
    """Categories from largest to smallest, with each one's share and the running share."""
    total = spending(table).groupby("category").spent.sum().sort_values(ascending=False)
    share = total / total.sum()
    return pd.DataFrame({"spent": total, "share": share, "running": share.cumsum()})


def control_chart(table):
    """Weekly everyday spending on an individuals chart.

    The centre line is the median and the limit uses the median moving range, so the
    unusual weeks we want to find do not stretch the limit that should catch them.
    """
    rows = spending(table)
    rows = rows[~rows.category.isin(FIXED)]
    week = rows.date.dt.to_period("W-SUN").dt.start_time
    first, last = table.date.min(), table.date.max()
    weekly = rows.groupby(week).spent.sum()
    full = pd.date_range(first + pd.offsets.Day((7 - first.weekday()) % 7), last - pd.offsets.Day(6), freq="7D")
    weekly = weekly.reindex(full, fill_value=0.0)
    centre = weekly.median()
    limit = centre + D4_MEDIAN * weekly.diff().abs().median()
    biggest = rows.assign(week=week).sort_values("spent").groupby("week").last()
    out = pd.DataFrame({"spent": weekly, "unusual": weekly > limit})
    out["biggest"] = biggest.merchant.reindex(out.index)
    out["biggest_amount"] = biggest.spent.reindex(out.index)
    return out, centre, limit


def bills(table, days=30):
    """Find charges that repeat about once a month, and predict the next ones."""
    end, out = table.date.max(), []
    for merchant, rows in spending(table).query("spent > 0").groupby("merchant"):
        gaps = rows.date.sort_values().diff().dt.days.dropna()
        if len(gaps) < 3 or merchant == "Unknown" or not 26 <= gaps.median() <= 35:
            continue
        if ((gaps - gaps.median()).abs() <= 5).mean() < 0.7:
            continue
        due = rows.date.max() + pd.DateOffset(months=1)
        if end < due <= end + pd.Timedelta(days=days):
            recent = rows.sort_values("date").spent.tail(3)
            out.append([due, merchant, rows.category.iloc[0], recent.median()])
    return pd.DataFrame(out, columns=["due", "bill", "category", "expected"]).sort_values("due", ignore_index=True)
