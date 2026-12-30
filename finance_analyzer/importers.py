"""Read each bank's CSV into one table of plain text. No cleaning happens here."""
import csv
import io
from pathlib import Path

import pandas as pd

COLUMNS = ["file", "line", "account", "raw_date", "raw_description", "raw_amount", "reference", "bank_category", "flip_sign"]


def _layout(first_row):
    """Work out the bank from the first row, so files can have any name."""
    names = [c.strip().lower() for c in first_row]
    if "trans. date" in names:
        return dict(account="Discover", date=names.index("trans. date"), text=names.index("description"),
                    amount=names.index("amount"), ref=None, cat=names.index("category") if "category" in names else None,
                    header=True, flip=True)
    if names[:3] == ["date", "description", "amount"]:
        ref = names.index("reference") if "reference" in names else None
        card = "appears on your statement as" in names
        return dict(account="Amex Gold" if card else "Amex Savings", date=0, text=1, amount=2,
                    ref=ref, cat=names.index("category") if "category" in names else None, header=True, flip=card)
    if len(first_row) == 5 and first_row[2].strip() == "*":
        return dict(account="Wells Fargo Checking", date=0, amount=1, text=4, ref=None, cat=None,
                    header=False, flip=False)
    raise ValueError(f"Unknown CSV layout. First row: {first_row}")


def read_file(source):
    """Read a path, or an uploaded file that has a name and bytes."""
    if hasattr(source, "getvalue"):
        name, text = source.name, source.getvalue().decode("utf-8-sig")
    else:
        name, text = Path(source).name, Path(source).read_text(encoding="utf-8-sig")
    rows = list(csv.reader(io.StringIO(text, newline="")))
    if not rows:
        raise ValueError(f"{name} is empty")
    try:
        k = _layout(rows[0])
    except ValueError as e:
        raise ValueError(f"{name}: {e}") from None
    def cell(row, column):
        return row[column].strip() if column is not None and column < len(row) else ""

    out = []
    for line, row in enumerate(rows, start=1):
        if (line == 1 and k["header"]) or not any(c.strip() for c in row):
            continue
        if len(row) <= max(k["date"], k["text"], k["amount"]):
            raise ValueError(f"{name}, line {line}: expected more columns, got {row}")
        out.append([name, line, k["account"], row[k["date"]], row[k["text"]], row[k["amount"]],
                    cell(row, k["ref"]), cell(row, k["cat"]), k["flip"]])
    return pd.DataFrame(out, columns=COLUMNS)


def read_files(paths):
    return pd.concat([read_file(p) for p in paths], ignore_index=True)


NOT_TRANSACTIONS = {"truth.csv", "statements.csv"}


def read_folder(folder):
    """Return (raw rows, statement balances or None) for a folder of CSVs."""
    folder = Path(folder)
    raw = read_files(sorted(p for p in folder.glob("*.csv") if p.name not in NOT_TRANSACTIONS))
    path = folder / "statements.csv"
    return raw, read_statements(path) if path.exists() else None


def read_statements(source):
    return pd.read_csv(source, parse_dates=["start", "end"])
