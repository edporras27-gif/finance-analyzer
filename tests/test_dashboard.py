"""Drives the real dashboard in a browser with Playwright. Skipped if no browser is installed."""
import subprocess
import sys
import time
import urllib.request

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
URL = "http://localhost:8765"


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as p:
        for options in ({}, {"channel": "chrome"}):
            try:
                b = p.chromium.launch(**options)
                break
            except sync_api.Error:
                continue
        else:
            pytest.skip("no browser installed")
        server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true", "--server.port", "8765"])
        for _ in range(60):
            try:
                urllib.request.urlopen(URL + "/_stcore/health")
                break
            except OSError:
                time.sleep(0.5)
        yield b
        b.close()
        server.terminate()


@pytest.fixture
def page(browser):
    p = browser.new_page(viewport={"width": 1280, "height": 900})
    p.goto(URL)
    p.get_by_text("Download clean transactions").wait_for(timeout=30000)
    yield p
    p.close()


def ok(page):
    return page.locator("[data-testid=stException]").count() == 0


def test_sample_loads(page):
    assert ok(page) and page.locator(".js-plotly-plot").count() == 4
    assert page.get_by_text("4 of 52 weeks went over the control limit").is_visible()


def test_changing_month_changes_the_numbers(page):
    page.get_by_text("Every category is within budget.").wait_for()
    page.locator("[data-testid=stSelectbox] input").click()
    page.get_by_role("option", name="May 2026").click()
    page.get_by_text("Over budget: Shopping").wait_for(timeout=10000)
    assert ok(page)


def test_upload_replaces_the_sample(page, sample):
    page.get_by_text("Use your own files").click()
    page.locator("input[type=file]").first.set_input_files([sample / "discover.csv", sample / "wells_fargo_checking.csv"])
    page.get_by_text("Your files").first.wait_for(timeout=15000)
    page.get_by_text("from 2 accounts").wait_for()
    assert ok(page)


def test_wrong_file_gets_a_clear_message(page, tmp_path):
    (tmp_path / "recipe.csv").write_text("flour,eggs\n1,2\n")
    page.get_by_text("Use your own files").click()
    page.locator("input[type=file]").first.set_input_files(tmp_path / "recipe.csv")
    page.get_by_text("Couldn't read those files. recipe.csv").wait_for(timeout=15000)
    assert ok(page)


def test_phone_width_has_no_sideways_scroll(browser):
    p = browser.new_page(viewport={"width": 390, "height": 844})
    p.goto(URL)
    p.get_by_text("Download clean transactions").wait_for(timeout=30000)
    assert p.evaluate("document.documentElement.scrollWidth") <= 390
