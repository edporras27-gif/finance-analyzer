import pandas as pd
import pytest

from finance_analyzer import analyze
from finance_analyzer.categorize import categorize
from finance_analyzer.clean import clean
from finance_analyzer.evaluate import score
from finance_analyzer.generate import generate
from finance_analyzer.importers import read_file, read_folder
from finance_analyzer.pipeline import run

HEADER = "Trans. Date,Post Date,Description,Amount,Category\n"


def statement(closing, account="Discover"):
    return pd.DataFrame([[account, pd.Timestamp("2026-03-01"), pd.Timestamp("2026-03-31"), 0.0, closing]],
                        columns=["account", "start", "end", "opening_balance", "closing_balance"])


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_meets_the_spec_targets(tmp_path, seed):
    generate(tmp_path, seed)
    s = score(tmp_path)
    assert s["caught"] / s["planted"] >= 0.95
    assert s["category_accuracy"] >= 0.90
    assert s["lost"] == 0 and s["silent_amounts"] == 0 and s["wrong_dates"] == 0


@pytest.mark.parametrize("closing,kept,action", [(20, 1, "removed"), (40, 2, "confirmed"), (33, 2, "flagged")])
def test_the_balance_decides_what_a_repeat_is(tmp_path, closing, kept, action):
    (tmp_path / "d.csv").write_text(HEADER + "03/05/2026,03/06/2026,NETFLIX,20.00,\n" * 2)
    table, log, report, _ = run(read_file(tmp_path / "d.csv"), statement(closing))
    assert len(table) == kept and log.action.iloc[-1] == action
    assert report.balanced.iloc[0] == (closing != 33)


def test_ambiguous_gap_changes_nothing(tmp_path):
    """Either of two equal pairs could be the duplicate, so neither is removed."""
    rows = ["03/05/2026,03/06/2026,NETFLIX,20.00,\n"] * 2 + ["03/09/2026,03/09/2026,SPOTIFY,20.00,\n"] * 2
    (tmp_path / "d.csv").write_text(HEADER + "".join(rows))
    table, _, report, _ = run(read_file(tmp_path / "d.csv"), statement(60))
    assert len(table) == 4 and not report.balanced.iloc[0]


def test_shops_are_learned_and_corrections_win(tmp_path):
    (tmp_path / "d.csv").write_text(HEADER + "03/05/2026,03/05/2026,SQ *ZED CAFE,9.00,Restaurants\n03/08/2026,03/08/2026,SQ *ZED CAFE,8.00,\n")
    table, log = clean(read_file(tmp_path / "d.csv"))
    result, _, learned = categorize(table, log)
    assert list(result.category) == ["Eating out"] * 2 and learned == {"Zed Cafe": "Eating out"}
    result, _, _ = categorize(table, log, {"Zed Cafe": "Groceries"})
    assert list(result.category) == ["Groceries"] * 2


def test_control_chart_finds_the_planted_spikes():
    table, *_ = run(*read_folder("data/sample"))
    weeks, _, _ = analyze.control_chart(table)
    assert list(weeks.index[weeks.unusual].strftime("%Y-%m-%d")) == ["2026-02-09", "2026-05-18", "2026-08-10", "2026-10-05"]


def test_transfers_are_not_spending(sample):
    table, *_ = run(*read_folder(sample))
    assert "Transfer" not in set(analyze.spending(table).category)
    assert table[table.merchant.str.contains("card payment")].is_transfer.all()


def test_bills_include_rent_but_not_groceries(sample):
    table, *_ = run(*read_folder(sample))
    names = set(analyze.bills(table).bill)
    assert "Palo Verde Apartments" in names and "Trader Joe's" not in names
