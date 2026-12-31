"""Measure the sample size and age of a CSV. Prints facts and cautions, not a verdict."""
import argparse
import sys

import pandas as pd


def find_date_column(df):
    """The column that reads as dates most often, if at least 80% of it does."""
    best, share = None, 0.8
    for name in df.columns:
        if pd.api.types.is_numeric_dtype(df[name]):
            continue
        good = pd.to_datetime(df[name], errors="coerce", format="mixed").notna().mean()
        if good > share or (good == share and best is None):
            best, share = name, good
    return best


def check(df, date=None, group=None, max_age=365, min_rows=30, today=None):
    """Return (facts, cautions)."""
    facts, cautions = [f"Rows: {len(df)}"], []
    if len(df) < min_rows:
        cautions.append(f"Sample size: only {len(df)} rows, under the minimum of {min_rows}")
    repeats = int(df.duplicated().sum())
    if repeats:
        cautions.append(f"Sample size: {repeats} row(s) are exact repeats, so the real sample may be smaller")
    if group:
        sizes = df[group].value_counts(dropna=False)
        thin = sizes[sizes < min_rows]
        facts.append(f"Groups in {group}: {len(sizes)}, from {sizes.min()} to {sizes.max()} rows")
        if len(thin):
            cautions.append(f"Sample size: {len(thin)} of {len(sizes)} groups have under {min_rows} rows: "
                            + ", ".join(f"{k} ({v})" for k, v in thin.items()))
    date = date or find_date_column(df)
    if date is None:
        cautions.append("Age: no date column found, so the age is unknown")
        return facts, cautions
    days = pd.to_datetime(df[date], errors="coerce", format="mixed")
    if days.isna().all():
        cautions.append(f"Age: nothing in {date} reads as a date")
        return facts, cautions
    today = pd.Timestamp(today) if today else pd.Timestamp.now().normalize()
    age = (today - days.max()).days
    facts += [f"Dates ({date}): {days.min():%Y-%m-%d} to {days.max():%Y-%m-%d}", f"Newest row: {age} days old"]
    if days.isna().any():
        cautions.append(f"Age: {int(days.isna().sum())} row(s) have no readable date")
    if age > max_age:
        cautions.append(f"Age: the newest row is {age} days old, over the limit of {max_age}")
    if age < 0:
        cautions.append(f"Age: some dates are in the future, up to {days.max():%Y-%m-%d}")
    ordered = days.dropna().drop_duplicates().sort_values().reset_index(drop=True)
    gaps = ordered.diff().dt.days.dropna()
    if len(gaps) and gaps.max() > max(7, 5 * gaps.median()):
        end = ordered.loc[gaps.idxmax()]
        cautions.append(f"Age: a gap of {int(gaps.max())} days ends on {end:%Y-%m-%d}, usually {gaps.median():.0f}")
    return facts, cautions


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file")
    p.add_argument("--date")
    p.add_argument("--group")
    p.add_argument("--max-age", type=int, default=365)
    p.add_argument("--min-rows", type=int, default=30)
    a = p.parse_args()
    df = pd.read_csv(a.file)
    for name in (a.date, a.group):
        if name and name not in df.columns:
            sys.exit(f"No column called {name}. Columns: {', '.join(map(str, df.columns))}")
    facts, cautions = check(df, a.date, a.group, a.max_age, a.min_rows)
    print("\n".join(facts))
    print("\nCautions:" if cautions else "\nNo cautions on size or age.")
    print("\n".join(f"- {c}" for c in cautions))
    print("\nSource: not checked here. Ask who made this data, how and why.")
