import pytest

from finance_analyzer.clean import clean, parse_amount, parse_date
from finance_analyzer.evaluate import score
from finance_analyzer.generate import generate
from finance_analyzer.importers import read_file, read_files


@pytest.mark.parametrize("text", ["03/05/2026", "2026-03-05", "05 Mar 2026", "03-05-26"])
def test_dates_in_every_known_format(text):
    assert parse_date(text)[0].strftime("%Y-%m-%d") == "2026-03-05"


def test_impossible_date_is_not_guessed():
    assert parse_date("02/30/2026")[0] is None


@pytest.mark.parametrize("text,value", [("$1,234.50", 1234.5), ("($45.20)", -45.2), (" 12.50 USD", 12.5), ("abc", None), ("", None)])
def test_amounts(text, value):
    assert parse_amount(text) == value


def test_charges_are_negative_for_every_bank(tmp_path):
    (tmp_path / "a.csv").write_text('03/05/2026,-20.00,*,,NETFLIX\n')
    (tmp_path / "b.csv").write_text("Trans. Date,Post Date,Description,Amount,Category\n03/05/2026,03/06/2026,NETFLIX,20.00,\n")
    table, _ = clean(read_files([tmp_path / "a.csv", tmp_path / "b.csv"]))
    assert list(table.amount) == [-20, -20]


def test_repeat_purchase_is_kept_and_flagged_without_a_reference(tmp_path):
    (tmp_path / "d.csv").write_text("Trans. Date,Post Date,Description,Amount,Category\n" + "03/05/2026,03/06/2026,NETFLIX,20.00,\n" * 2)
    table, log = clean(read_file(tmp_path / "d.csv"))
    assert len(table) == 2 and list(log.issue) == ["possible_duplicate"]


def test_unknown_layout_names_the_file(tmp_path):
    (tmp_path / "x.csv").write_text("foo,bar\n1,2\n")
    with pytest.raises(ValueError, match="x.csv"):
        read_file(tmp_path / "x.csv")


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_meets_the_spec_target(tmp_path, seed):
    generate(tmp_path, seed)
    s = score(tmp_path)
    assert s["caught"] / s["planted"] >= 0.95
    assert s["silent_amount_errors"] == 0 and s["wrong_dates"] == 0 and len(s["wrong_names"]) == 0


def test_transfers_balance(tmp_path):
    """Card payments appear in two files. Marked as transfers, they are not counted as spending."""
    generate(tmp_path, 1)
    table, _ = clean(read_files([p for p in tmp_path.glob("*.csv") if p.name != "truth.csv"]))
    assert table[table.merchant.isin(["Amex card payment", "Discover card payment"])].is_transfer.all()
