"""Score the pipeline against the correct answers in truth.csv."""
import argparse
from pathlib import Path

import pandas as pd

from .importers import read_folder
from .pipeline import run


def score(folder):
    truth = pd.read_csv(Path(folder) / "truth.csv", keep_default_na=False, parse_dates=["date"])
    table, log, report, _ = run(*read_folder(folder))
    key = ["file", "line"]
    both = truth.merge(table, on=key, how="left", suffixes=("_true", ""), indicator=True)
    both["kept"] = both._merge == "both"
    both["estimated"] = both.set_index(key).index.isin(log[log.issue == "impossible_date"].set_index(key).index)
    copy = both.error == "duplicate"
    right_amount = (both.amount - both.amount_true).abs() < 0.005
    flagged = both.review.fillna("") != ""
    # Which planted errors ended up right, with no help? A copy is right when it is gone.
    checks = {"duplicate": ~both.kept, "wrong_sign": right_amount, "amount_format": right_amount,
              "date_format": both.date == both.date_true,
              "impossible_date": both.date.dt.to_period("M") == both.date_true.dt.to_period("M"),
              "missing_description": both.category == both.category_true}
    planted = both[both.error != ""].copy()
    planted["resolved"] = [bool(checks[e][i]) for i, e in planted.error.items()]
    planted["flagged"] = flagged[planted.index]
    real = both[~copy & both.kept]
    return dict(
        rows=len(truth), planted=len(planted), resolved=int(planted.resolved.sum()),
        caught=int((planted.resolved | planted.flagged).sum()),
        by_type=planted.groupby("error")[["resolved", "flagged"]].sum().join(planted.error.value_counts().rename("planted")),
        lost=int((~copy & ~both.kept).sum()), still_flagged=int((table.review != "").sum()),
        silent_amounts=int((~right_amount & both.kept & ~flagged & ~copy).sum()),
        wrong_dates=int(((real.date != real.date_true) & ~real.estimated).sum()),
        category_accuracy=(real.category == real.category_true).mean(),
        wrong_categories=real[real.category != real.category_true][["raw_description", "category", "category_true"]],
        balanced=int(report.balanced.sum()), statements=len(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", default="data/sample")
    s = score(p.parse_args().folder)
    print(f"{s['rows']} rows, {s['planted']} planted errors: {s['resolved']} resolved automatically, {s['caught']} resolved or flagged")
    print(s["by_type"].to_string())
    print(f"Rows still flagged: {s['still_flagged']}. Good rows lost: {s['lost']}. Wrong amounts not flagged: {s['silent_amounts']}. Wrong dates: {s['wrong_dates']}.")
    print(f"Statements balanced: {s['balanced']} of {s['statements']}. Right category: {s['category_accuracy']:.1%}")
    print(s["wrong_categories"].to_string(index=False))
