"""Read each bank's CSV into one table of plain text. No cleaning happens here."""
import csv
from pathlib import Path

import pandas as pd

COLUMNS = ["file", "line", "account", "raw_date", "raw_description", "raw_amount", "reference", "flip_sign"]


def _layout(first_row):
    """Work out the bank from the first row, so files can have any name."""
    names = [c.strip().lower() for c in first_row]
    if "trans. date" in names:
        return dict(account="Discover", date=names.index("trans. date"), text=names.index("description"),
                    amount=names.index("amount"), ref=None, header=True, flip=True)
    if names[:3] == ["date", "description", "amount"]:
        ref = names.index("reference") if "reference" in names else None
        card = "appears on your statement as" in names
        return dict(account="Amex Gold" if card else "Amex Savings", date=0, text=1, amount=2,
                    ref=ref, header=True, flip=card)
    if len(first_row) == 5 and first_row[2].strip() == "*":
        return dict(account="Wells Fargo Checking", date=0, amount=1, text=4, ref=None, header=False, flip=False)
    raise ValueError(f"Unknown CSV layout. First row: {first_row}")


def read_file(path):
    path = Path(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError(f"{path.name} is empty")
    try:
        k = _layout(rows[0])
    except ValueError as e:
        raise ValueError(f"{path.name}: {e}") from None
    out = []
    for line, row in enumerate(rows, start=1):
        if (line == 1 and k["header"]) or not any(c.strip() for c in row):
            continue
        if len(row) <= max(k["date"], k["text"], k["amount"]):
            raise ValueError(f"{path.name}, line {line}: expected more columns, got {row}")
        out.append([path.name, line, k["account"], row[k["date"]], row[k["text"]], row[k["amount"]],
                    row[k["ref"]].strip() if k["ref"] is not None else "", k["flip"]])
    return pd.DataFrame(out, columns=COLUMNS)


def read_files(paths):
    return pd.concat([read_file(p) for p in paths], ignore_index=True)
