"""Run every step. `python -m finance_analyzer.pipeline FOLDER` writes the results to FOLDER/results."""
import argparse
from pathlib import Path

from .categorize import categorize, load_learned, save_learned
from .clean import clean
from .importers import read_folder
from .reconcile import reconcile


def run(raw, statements=None, learned=None):
    """Return (table, change log, statement report or None, learned shops)."""
    table, log = clean(raw)
    report = None
    if statements is not None:
        table, log, report = reconcile(table, log, statements)
    table, log, learned = categorize(table, log, learned)
    return table, log, report, learned


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", default="data/sample")
    folder = Path(p.parse_args().folder)
    table, log, report, learned = run(*read_folder(folder), load_learned())
    out = folder / "results"
    out.mkdir(exist_ok=True)
    table.to_csv(out / "transactions.csv", index=False)
    log.to_csv(out / "change_log.csv", index=False)
    save_learned(learned)
    print(f"{len(table)} transactions, {len(log)} log entries, {(table.review != '').sum()} rows still flagged. Saved in {out}")
    if report is not None:
        print(f"{report.balanced.sum()} of {len(report)} statements balance.")
