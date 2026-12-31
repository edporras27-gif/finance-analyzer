import importlib.util
from pathlib import Path

import pandas as pd

path = Path(".claude/skills/data-quality/scripts/check_data.py")
spec = importlib.util.spec_from_file_location("check_data", path)
check_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_data)


def frame(start, n, **extra):
    return pd.DataFrame({"when": pd.date_range(start, periods=n).strftime("%Y-%m-%d"), "value": range(n), **extra})


def test_good_data_has_no_cautions():
    assert check_data.check(frame("2026-09-01", 90), today="2026-12-01")[1] == []


def test_small_and_old_data_is_caught():
    text = " ".join(check_data.check(frame("2020-01-01", 8), today="2026-12-01")[1])
    assert "only 8 rows" in text and "over the limit" in text


def test_thin_group_is_caught_inside_a_large_file():
    df = frame("2026-09-01", 90, shift=["day"] * 86 + ["night"] * 4)
    assert "night (4)" in check_data.check(df, group="shift", today="2026-12-01")[1][0]


def test_gap_and_future_dates_are_caught():
    df = pd.concat([frame("2026-06-01", 40), frame("2026-11-01", 60)])
    text = " ".join(check_data.check(df, today="2026-12-01")[1])
    assert "gap of" in text and "in the future" in text


def test_missing_dates_are_reported():
    assert "no date column" in check_data.check(pd.DataFrame({"x": range(50)}))[1][0]
