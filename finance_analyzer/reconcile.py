"""Check each statement: opening balance + transactions should equal the closing balance.

This is a mass balance for money. When a statement does not balance, look for the one
combination of flagged rows (remove a duplicate, flip a sign) that closes the gap to
the cent. If exactly one works, the data has proved it. If none or several work, nothing
is changed and the statement is reported.
"""
from itertools import product

import pandas as pd

CARDS = {"Amex Gold", "Discover"}  # their statements show what is owed
MAX_FLAGS = 10  # 2^10 combinations; beyond this a match could be a coincidence


def _cents(x):
    return round(x * 100)


def _solve(table, s):
    """Return (gap in cents, rows, every combination of flagged rows that closes the gap)."""
    rows = table[(table.account == s.account) & table.date.between(s.start, s.end)]
    change = (s.closing_balance - s.opening_balance) * (-1 if s.account in CARDS else 1)
    gap = _cents(change) - sum(_cents(a) for a in rows.amount.dropna())
    choices = []
    for i, r in rows[rows.review != ""].iterrows():
        options = [(i, None, 0)]
        if "possible_duplicate" in r.review:
            options.append((i, "remove", -_cents(r.amount)))
        if "possible_wrong_sign" in r.review:
            options.append((i, "flip", -2 * _cents(r.amount)))
        if len(options) > 1:
            choices.append(options)
    if len(choices) > MAX_FLAGS or rows.amount.isna().any():
        return gap, rows, []
    return gap, rows, [c for c in product(*choices) if sum(x[2] for x in c) == gap]


def _place_estimated_dates(table, statements):
    """An estimated date near month end could belong to either statement. Use the one that balances."""
    for i, r in table[table.other_date.notna() & (table.other_date != table.date)].iterrows():
        near = [s for s in statements.itertuples() if s.account == r.account
                and (s.start <= r.date <= s.end or s.start <= r.other_date <= s.end)]
        if len(near) == 2:
            moved = table.copy()
            moved.at[i, "date"] = r.other_date
            if sum(len(_solve(moved, s)[2]) == 1 for s in near) > sum(len(_solve(table, s)[2]) == 1 for s in near):
                table.at[i, "date"] = r.other_date


def reconcile(table, log, statements):
    """Return (table, log, one row per statement)."""
    table, notes, remove, report = table.copy(), [], [], []

    def settle(i, issue, action, after):
        r = table.loc[i]
        notes.append([r.file, r.line, action, issue, f"{r.amount:.2f}", after])
        left = [f for f in r.review.split(", ") if f and f != issue]
        table.at[i, "review"] = ", ".join(left)

    _place_estimated_dates(table, statements)
    for s in statements.itertuples():
        gap, rows, found = _solve(table, s)
        if len(found) == 1:
            for i, action, _ in found[0]:
                review = table.at[i, "review"]
                if "possible_duplicate" in review:
                    if action == "remove":
                        settle(i, "possible_duplicate", "removed", "the statement balances without it")
                        remove.append(i)
                    else:
                        settle(i, "possible_duplicate", "confirmed", "the statement balances with it")
                if "possible_wrong_sign" in review:
                    if action == "flip":
                        settle(i, "possible_wrong_sign", "fixed", f"{-table.at[i, 'amount']:.2f}")
                        table.at[i, "amount"] = -table.at[i, "amount"]
                    elif action is None:
                        settle(i, "possible_wrong_sign", "confirmed", "the statement balances with it")
        fixed = sum(x[1] is not None for x in found[0]) if len(found) == 1 else 0
        report.append([s.account, s.start, s.end, len(rows), gap / 100, fixed, len(found) == 1])

    log = pd.concat([log, pd.DataFrame(notes, columns=log.columns)], ignore_index=True)
    report = pd.DataFrame(report, columns=["account", "start", "end", "rows", "gap_before", "rows_fixed", "balanced"])
    return table.drop(index=remove).reset_index(drop=True), log, report
