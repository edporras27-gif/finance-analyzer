"""Clean imported transactions.

One principle: fix what the data proves, flag what it only suggests.
Every fix and every flag goes in the change log. Flagged rows stay in the table,
and reconcile.py then settles the flags that the statement balances can prove.
"""
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

RULES = Path(__file__).parent.parent / "config" / "merchants.csv"
DATE_FORMATS = ["%m/%d/%Y", "%Y-%m-%d", "%d %b %Y", "%m-%d-%y"]
MAX_DAYS_FROM_MIDDLE = 550  # a date further than this from the file's middle date is a typo


def parse_date(text):
    """Return (date or None, whether it was already in the normal format)."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt), fmt == DATE_FORMATS[0]
        except ValueError:
            pass
    return None, False


def parse_amount(text):
    """Return a number or None. Brackets mean negative, as in accounting."""
    t = text.strip()
    negative = t.startswith("(") and t.endswith(")")
    t = re.sub(r"[()$,\s]|USD", "", t)
    if not re.fullmatch(r"[+-]?\d+(\.\d+)?", t):
        return None
    return -float(t) if negative else float(t)


def tidy_name(text):
    """Readable name for a merchant that no rule matches."""
    t = re.sub(r"^(SQ|TST|PY|SP|PP)\s*\*?\s*", "", text.strip().upper())
    return re.sub(r"\s+", " ", re.sub(r"[#*]?\d+", "", t)).strip().title()


def load_rules(path=RULES):
    rules = pd.read_csv(path)
    return [(re.compile(r.pattern, re.I), r.merchant, r.category) for r in rules.itertuples()]


def clean(raw, rules=None):
    """Return (clean table, change log). Amounts are negative when money leaves."""
    rules = rules or load_rules()
    log, flags = [], {i: [] for i in raw.index}

    def note(i, action, issue, before, after=""):
        r = raw.loc[i]
        log.append([r.file, r.line, action, issue, before, after])
        if action == "flagged":
            flags[i].append(issue)

    df = raw.copy()

    # 1. Dates
    dates = {}
    for i, text in df.raw_date.items():
        value, normal = parse_date(text)
        dates[i] = value
        if value is None:
            pass  # handled below, once the other dates are known
        elif not normal:
            note(i, "fixed", "date_format", text, value.strftime("%m/%d/%Y"))
    df["date"] = pd.to_datetime(pd.Series(dates))
    df["other_date"] = pd.Series(pd.NaT, index=df.index, dtype=df.date.dtype)
    for _, group in df.groupby("file"):
        far = (group.date - group.date.median()).abs().dt.days > MAX_DAYS_FROM_MIDDLE
        df.loc[group.index[far], "date"] = pd.NaT
        # Bank files are in date order, so a bad date sits between its neighbours.
        near = df.loc[group.index, "date"].ffill().bfill()
        after = df.loc[group.index, "date"].bfill().ffill()
        for i in group.index[df.loc[group.index, "date"].isna()]:
            if pd.isna(near[i]):
                note(i, "flagged", "impossible_date", df.at[i, "raw_date"])
            else:
                note(i, "estimated", "impossible_date", df.at[i, "raw_date"], f"{near[i]:%m/%d/%Y}")
                df.at[i, "date"], df.at[i, "other_date"] = near[i], after[i]

    # 2. Amounts, with one sign rule for every account
    amounts = {}
    for i, r in df.iterrows():
        value = parse_amount(r.raw_amount)
        if value is None:
            note(i, "flagged", "unreadable_amount", r.raw_amount)
        elif not re.fullmatch(r"-?\d+(\.\d+)?", r.raw_amount):
            note(i, "fixed", "amount_format", r.raw_amount, f"{value:.2f}")
        amounts[i] = None if value is None else (-value if r.flip_sign else value)
    df["amount"] = pd.Series(amounts, dtype="float64")

    # 3. Merchant names. Routine, so they are kept beside raw_description, not logged one by one.
    names, categories = {}, {}
    for i, text in df.raw_description.items():
        if not text.strip():
            names[i], categories[i] = "Unknown", ""
            note(i, "flagged", "missing_description", "")
            continue
        for pattern, merchant, category in rules:
            if pattern.search(text):
                names[i], categories[i] = merchant, category
                break
        else:
            names[i], categories[i] = tidy_name(text), ""
            note(i, "flagged", "unknown_merchant", text, names[i])
    df["merchant"], df["category"] = pd.Series(names), pd.Series(categories)
    df["is_transfer"] = df.category == "Transfer"

    # 4. Duplicates. A repeated bank reference proves one; matching details only suggest one.
    has_ref = df.reference != ""
    proven = has_ref & df.duplicated(["account", "reference"])
    likely = ~has_ref & df.duplicated(["account", "raw_date", "raw_description", "raw_amount"])
    for i in df.index[proven]:
        note(i, "removed", "duplicate", f"reference {df.at[i, 'reference']}")
    for i in df.index[likely]:
        note(i, "flagged", "possible_duplicate", df.at[i, "raw_description"], "same account, date, text and amount")

    # 5. Wrong signs. Money arriving from a shop that is not marked as a refund.
    usual = df[~df.is_transfer].groupby("merchant").amount.median()
    for i, r in df[~proven & ~df.is_transfer & (df.amount > 0)].iterrows():
        if usual.get(r.merchant, 0) < 0 and not re.search(r"REFUND|RETURN|CREDIT", r.raw_description, re.I):
            note(i, "flagged", "possible_wrong_sign", f"{r.amount:.2f}", "money in from a shop, not marked as a refund")

    df["review"] = pd.Series({i: ", ".join(f) for i, f in flags.items()})
    keep = ["date", "account", "merchant", "amount", "category", "is_transfer", "review", "raw_description",
            "bank_category", "other_date", "file", "line"]
    log = pd.DataFrame(log, columns=["file", "line", "action", "issue", "before", "after"])
    return df.loc[~proven, keep].reset_index(drop=True), log.sort_values(["file", "line"]).reset_index(drop=True)
