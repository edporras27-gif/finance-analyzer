"""Score the cleaner against the planted errors in truth.csv."""
import argparse
from pathlib import Path

import pandas as pd

from .clean import clean
from .importers import read_files

# Which log entry counts as catching each planted error.
CAUGHT_BY = {"date_format": {"date_format"}, "impossible_date": {"impossible_date"},
             "amount_format": {"amount_format"}, "wrong_sign": {"possible_wrong_sign"},
             "missing_description": {"missing_description"}, "duplicate": {"duplicate", "possible_duplicate"}}


def score(folder):
    folder = Path(folder)
    truth = pd.read_csv(folder / "truth.csv", keep_default_na=False, parse_dates=["date"])
    table, log = clean(read_files(sorted(p for p in folder.glob("*.csv") if p.name != "truth.csv")))
    issues = {}
    for r in log.itertuples():
        issues.setdefault((r.file, r.line), set()).add(r.issue)
    planted = truth[truth.error != ""]
    caught = [bool(issues.get((r.file, r.line), set()) & CAUGHT_BY[r.error]) for r in planted.itertuples()]
    by_type = planted.assign(caught=caught).groupby("error").caught.agg(["sum", "count"])

    both = table.merge(truth, on=["file", "line"], suffixes=("", "_true"))
    dated, named = both[both.date.notna()], both[both.raw_description.str.strip() != ""]
    unflagged = both[both.review == ""]
    good = {(r.file, r.line) for r in truth[truth.error == ""].itertuples()}
    on_good = pd.Series([(r.file, r.line) in good for r in log.itertuples()], index=log.index)
    alarms = log[on_good & (log.issue != "unknown_merchant")]
    return dict(rows=len(truth), by_type=by_type, caught=int(sum(caught)), planted=len(planted),
                false_alarms=alarms,
                wrong_dates=int((dated.date != dated.date_true).sum()),
                wrong_names=named[named.merchant != named.merchant_true],
                silent_amount_errors=int(((unflagged.amount - unflagged.amount_true).abs() > 0.005).sum()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", default="data/sample")
    s = score(p.parse_args().folder)
    print(f"{s['rows']} rows, {s['caught']} of {s['planted']} planted errors caught ({s['caught'] / s['planted']:.1%})")
    print(s["by_type"].to_string())
    print(f"False alarms on good rows: {len(s['false_alarms'])}")
    if len(s["false_alarms"]):
        print(s["false_alarms"].to_string(index=False))
    print(f"Wrong dates: {s['wrong_dates']}. Wrong merchant names: {len(s['wrong_names'])}. "
          f"Wrong amounts not flagged: {s['silent_amount_errors']}.")
    if len(s["wrong_names"]):
        print(s["wrong_names"][["raw_description", "merchant", "merchant_true"]].to_string(index=False))
