"""Give every transaction a category, without asking.

Order of trust: your rules (config/merchants.csv), then shops learned earlier
(config/learned_shops.csv), then the category the bank printed. A shop named by the bank
is remembered, so later rows without a bank category still get one. To correct a learned
shop, edit its row in learned_shops.csv: learned rows are never overwritten.
"""
from pathlib import Path

import pandas as pd

CONFIG = Path(__file__).parent.parent / "config"
LEARNED = CONFIG / "learned_shops.csv"
NONE = "Uncategorized"


def load_learned(path=LEARNED):
    return dict(pd.read_csv(path).values) if Path(path).exists() else {}


def save_learned(learned, path=LEARNED):
    pd.DataFrame(sorted(learned.items()), columns=["shop", "category"]).to_csv(path, index=False)


def _other_side(table, r):
    """The name of a transfer of the same amount, the other way, in another account."""
    near = (table.date - r.date).abs().dt.days <= 3
    same = near & (table.account != r.account) & ((table.amount + r.amount).abs() < 0.005) & table.is_transfer
    return table.merchant[same].iloc[0] if same.any() else ""


def categorize(table, log, learned=None):
    """Return (table, log, learned shops)."""
    table, learned, notes = table.copy(), dict(learned or {}), []
    bank = pd.read_csv(CONFIG / "bank_categories.csv")

    def from_bank(text):
        return next((c for part, c in bank.values if part.lower() in text.lower()), "")

    guess = table.bank_category.map(from_bank)
    unknown = (table.category == "") & (table.merchant != "Unknown")
    for shop, rows in table[unknown & (guess != "")].groupby("merchant"):
        learned.setdefault(shop, guess[rows.index].mode()[0])
    for i, r in table[table.category == ""].iterrows():
        learned_name = r.merchant in learned
        category = learned.get(r.merchant) or guess[i] or NONE
        source = "learned shop" if learned_name else "bank category"
        if category == NONE and _other_side(table, r):
            table.at[i, "merchant"] = _other_side(table, r)
            category, source = "Transfer", "same amount moved the other way in another account"
        table.at[i, "category"] = category
        if category != NONE:
            issue = "unknown_merchant" if r.merchant != "Unknown" else "missing_description"
            notes.append([r.file, r.line, "categorized", issue, r.bank_category or r.raw_description,
                          f"{category} ({source})"])
            table.at[i, "review"] = ", ".join(f for f in r.review.split(", ") if f and f != issue)
    table["is_transfer"] = table.category == "Transfer"
    log = pd.concat([log, pd.DataFrame(notes, columns=log.columns)], ignore_index=True)
    return table, log.sort_values(["file", "line"], kind="stable").reset_index(drop=True), learned
