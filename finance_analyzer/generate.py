"""Make a year of invented transactions in each bank's CSV layout, with known errors planted.

Nothing here comes from a real account. truth.csv records the correct answer for
every line, so evaluate.py can score the cleaner. statements.csv holds the monthly balances.
"""
import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

START, END = date(2025, 12, 1), date(2026, 11, 30)
CHECKING, GOLD, DISCOVER, SAVINGS = (
    "wells_fargo_checking.csv", "amex_gold.csv", "discover.csv", "amex_savings.csv")

# merchant: (ways banks print it, low price, high price, purchases per week, card)
SHOPS = {
    "Trader Joe's": (["TRADER JOE S #094 TEMPE AZ", "TRADER JOE'S #094"], 18, 70, 1.0, GOLD),
    "Fry's Food": (["FRYS-FOOD-DRG #0{n} TEMPE AZ", "FRY'S FOOD #{n}"], 12, 65, 0.8, GOLD),
    "Chipotle": (["CHIPOTLE {n} TEMPE AZ", "CHIPOTLE ONLINE"], 10, 19, 1.2, GOLD),
    "In-N-Out Burger": (["IN-N-OUT TEMPE", "IN N OUT BURGER {n}"], 8, 16, 0.6, GOLD),
    "Dutch Bros": (["TST* DUTCH BROS AZ{n}", "DUTCH BROS COFFEE"], 5, 9, 1.8, DISCOVER),
    "QuikTrip": (["QT {n} INSIDE TEMPE AZ", "QUIKTRIP #{n}"], 25, 48, 0.8, DISCOVER),
    "Amazon": (["AMZN MKTP US*{n}K", "AMAZON.COM*{n}"], 9, 60, 0.9, DISCOVER),
    "Target": (["TARGET 0000{n} TEMPE AZ", "TARGET.COM * {n}"], 11, 55, 0.5, DISCOVER),
    "Uber": (["UBER *TRIP HELP.UBER.COM", "UBER   TRIP"], 9, 28, 0.5, GOLD),
}
# Shops that no merchant rule knows, so the cleaner must ask instead of guess.
UNKNOWN = ["SQ *MESA MAKER FAIRE", "PY *SUNNYSLOPE BIKE", "SP DESERT PRINT CO", "SQ *LA PALMA STAND"]
UNKNOWN_NAMES = ["Mesa Maker Faire", "Sunnyslope Bike", "Desert Print Co", "La Palma Stand"]
UNKNOWN_CATEGORIES = ["Entertainment", "Transport", "Shopping", "Eating out"]
# What each card prints as the category. Banks label some shops in unhelpful ways, so the
# Mesa Maker Faire row is deliberately misleading (Discover and Amex call it merchandise).
BANK_CATEGORIES = {
    GOLD: {"Groceries": "Merchandise & Supplies-Groceries", "Eating out": "Restaurant-Restaurant",
           "Transport": "Transportation-Taxis & Coach", "Travel": "Travel-Airline",
           "Shopping": "Merchandise & Supplies-General Retail", "Entertainment": "Merchandise & Supplies-General Retail"},
    DISCOVER: {"Eating out": "Restaurants", "Transport": "Automotive", "Shopping": "Merchandise",
               "Entertainment": "Merchandise", "Utilities": "Services", "Insurance": "Insurance",
               "Subscriptions": "Services", "Transfer": "Payments and Credits"}}
OPENING = {CHECKING: 2400.0, SAVINGS: 4200.0, GOLD: 0.0, DISCOVER: 0.0}
ACCOUNTS = {CHECKING: "Wells Fargo Checking", SAVINGS: "Amex Savings", GOLD: "Amex Gold", DISCOVER: "Discover"}
SPIKES = [(date(2026, 2, 11), "Southwest Airlines", "SOUTHWES 526{n} DALLAS TX", 486.40, GOLD),
          (date(2026, 5, 20), "Best Buy", "BEST BUY 0000{n} TEMPE AZ", 749.99, DISCOVER),
          (date(2026, 8, 12), "Discount Tire", "DISCOUNT TIRE AZP {n}", 612.35, DISCOVER),
          (date(2026, 10, 7), "Southwest Airlines", "SOUTHWES 526{n} DALLAS TX", 538.20, GOLD)]


def true_categories():
    rules = Path(__file__).parent.parent / "config" / "merchants.csv"
    with open(rules, encoding="utf-8") as f:
        known = {r["merchant"]: r["category"] for r in csv.DictReader(f)}
    return known | dict(zip(UNKNOWN_NAMES, UNKNOWN_CATEGORIES))


def make_transactions(rng):
    """Correct transactions. Amounts are negative when money leaves the account."""
    rows = []

    def add(when, file, merchant, text, amount):
        if START <= when <= END:
            rows.append(dict(date=when, file=file, merchant=merchant,
                             text=text.format(n=rng.randint(100, 999)), amount=round(amount, 2), error=""))

    for m in range(12):
        first = date(2025 + (11 + m) // 12, (11 + m) % 12 + 1, 1)
        d = lambda n: first + timedelta(days=n - 1)
        add(d(1), CHECKING, "Palo Verde Apartments", "PALO VERDE APTS WEB PMTS", -975)
        summer = first.month in (6, 7, 8, 9)
        add(d(9), CHECKING, "Salt River Project", "SRP SUREPAY ELECTRIC", -rng.uniform(*((95, 150) if summer else (45, 75))))
        add(d(12), CHECKING, "Cox Communications", "COX COMM PHX BANKDRAFT", -55)
        add(d(6), DISCOVER, "T-Mobile", "TMOBILE*AUTO PAY", -45)
        add(d(17), DISCOVER, "Geico", "GEICO *AUTO MACON GA", -128.5)
        add(d(4), DISCOVER, "Spotify", "SPOTIFY USA", -5.99)
        add(d(21), DISCOVER, "Netflix", "NETFLIX.COM", -7.99)
        add(d(3), DISCOVER, "EoS Fitness", "EOS FITNESS TEMPE", -24.99)
        add(d(16), CHECKING, "Savings transfer", "AMEX SAVINGS ACH TRANSFER", -300)
        add(d(16), SAVINGS, "Savings transfer", "TRANSFER FROM CHECKING", 300)
        add(d(28), SAVINGS, "Savings interest", "INTEREST PAYMENT", 14 + m * 0.9)
        add(d(18), CHECKING, "Schwab contribution", "SCHWAB BROKERAGE MONEYLINK", -100)
    pay = date(2025, 12, 5)
    while pay <= END:
        add(pay, CHECKING, "Canyon Manufacturing payroll", "CANYON MFG PAYROLL PPD", 1385 + rng.uniform(-60, 60))
        pay += timedelta(days=14)
    day = START
    while day <= END:
        for merchant, (texts, low, high, weekly, file) in SHOPS.items():
            if rng.random() < weekly / 7:
                add(day, file, merchant, rng.choice(texts), -rng.uniform(low, high))
        day += timedelta(days=1)
    for _ in range(12):
        i = rng.randrange(4)
        add(START + timedelta(days=rng.randrange(364)), rng.choice([GOLD, DISCOVER]),
            UNKNOWN_NAMES[i], UNKNOWN[i], -rng.uniform(8, 60))
    for when, merchant, text, amount, file in SPIKES:
        add(when, file, merchant, text, -amount)
    # Genuine refunds and genuine repeat purchases: traps the cleaner must not "fix".
    for file, merchant, text in [(DISCOVER, "Amazon", "AMZN MKTP US REFUND"), (DISCOVER, "Target", "TARGET.COM REFUND")]:
        for _ in range(3):
            add(START + timedelta(days=rng.randrange(364)), file, merchant, text, rng.uniform(10, 50))
    for file, text, merchant in [(GOLD, "CHIPOTLE ONLINE", "Chipotle"), (DISCOVER, "DUTCH BROS COFFEE", "Dutch Bros")]:
        for _ in range(3):
            when, amount = START + timedelta(days=rng.randrange(364)), -rng.uniform(6, 15)
            add(when, file, merchant, text, amount)
            add(when, file, merchant, text, amount)
    # Each card is paid in full on the 25th, for what was charged since the last payment.
    for file, name, bank_text, card_text in [
            (GOLD, "Amex card payment", "AMERICAN EXPRESS ACH PMT", "AUTOPAY PAYMENT - THANK YOU"),
            (DISCOVER, "Discover card payment", "DISCOVER E-PAYMENT", "DIRECTPAY FULL BALANCE")]:
        last = START - timedelta(days=1)
        for m in range(12):
            due = date(2025 + (11 + m) // 12, (11 + m) % 12 + 1, 25)
            owed = -sum(r["amount"] for r in rows if r["file"] == file and last < r["date"] <= due
                        and "payment" not in r["merchant"])
            add(due, CHECKING, name, bank_text, -owed)
            add(due, file, name, card_text, owed)
            last = due
    categories = true_categories()
    for i, row in enumerate(rows):
        row["category"] = categories[row["merchant"]]
        # Some rows have no bank category, as in real exports.
        row["bank_category"] = "" if rng.random() < 0.15 else BANK_CATEGORIES.get(row["file"], {}).get(row["category"], "")
        row["ref"] = f"32026{rng.randrange(10**9, 10**10)}{i:04d}"
    return sorted(rows, key=lambda r: (r["date"], r["file"], r["text"]))


def plant_errors(rows, rng, each=12):
    """Damage some rows. `date` and `amount` stay correct; `show_*` is what the file prints."""
    for r in rows:
        r["show_date"] = r["date"].strftime("%m/%d/%Y")
        # Cards print charges as positive; bank accounts print them as negative.
        r["show_amount"] = f"{-r['amount'] if r['file'] in (GOLD, DISCOVER) else r['amount']:.2f}"
        r["show_text"] = r["text"]

    def pick(n, ok=lambda r: True):
        chosen = rng.sample([r for r in rows if not r["error"] and ok(r)], n)
        return chosen

    for r in pick(each):
        r["error"] = "date_format"
        r["show_date"] = r["date"].strftime(rng.choice(["%Y-%m-%d", "%d %b %Y", "%m-%d-%y"]))
    for r in pick(each // 2):
        r["error"] = "impossible_date"
        r["show_date"] = rng.choice([f"02/30/{r['date'].year}", f"13/{r['date'].day:02d}/{r['date'].year}",
                                     r["date"].strftime("%m/%d/2062")])
    for r in pick(each):
        r["error"] = "amount_format"
        v = float(r["show_amount"])
        r["show_amount"] = f"(${-v:,.2f})" if v < 0 else rng.choice([f"${v:,.2f}", f" {v:,.2f} USD"])
    for r in pick(each, lambda r: r["merchant"] in SHOPS and "REFUND" not in r["text"]):
        r["error"] = "wrong_sign"
        r["show_amount"] = f"{-float(r['show_amount']):.2f}"
    for r in pick(each // 2):
        r["error"] = "missing_description"
        r["show_text"] = ""
    copies = []
    for r in pick(each, lambda r: r["file"] != SAVINGS):
        copies.append({**r, "error": "duplicate"})
    return sorted(rows + copies, key=lambda r: (r["date"], r["file"], r["text"]))


def write_files(rows, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    headers = {
        CHECKING: None,
        GOLD: ["Date", "Description", "Amount", "Extended Details", "Appears On Your Statement As",
               "Address", "City/State", "Zip Code", "Country", "Reference", "Category"],
        DISCOVER: ["Trans. Date", "Post Date", "Description", "Amount", "Category"],
        SAVINGS: ["Date", "Description", "Amount"]}
    truth = []
    for file, header in headers.items():
        with open(folder / file, "w", newline="", encoding="utf-8") as f:
            out = csv.writer(f, lineterminator="\n")
            line = 0
            if header:
                out.writerow(header)
                line = 1
            for r in (r for r in rows if r["file"] == file):
                line += 1
                d, t, a = r["show_date"], r["show_text"], r["show_amount"]
                out.writerow({CHECKING: [d, a, "*", "", t],
                              GOLD: [d, t, a, "", t, "", "", "", "", r["ref"], r["bank_category"]],
                              DISCOVER: [d, d, t, a, r["bank_category"]],
                              SAVINGS: [d, t, a]}[file])
                truth.append([file, line, r["date"], f"{r['amount']:.2f}", r["merchant"], r["category"], r["error"]])
    with open(folder / "truth.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["file", "line", "date", "amount", "merchant", "category", "error"])
        out.writerows(truth)


def write_statements(rows, folder):
    """Opening and closing balances, as printed on monthly statements. Cards show what is owed."""
    with open(Path(folder) / "statements.csv", "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["account", "start", "end", "opening_balance", "closing_balance"])
        for file, balance in OPENING.items():
            card = -1 if file in (GOLD, DISCOVER) else 1
            for m in range(12):
                start = date(2025 + (11 + m) // 12, (11 + m) % 12 + 1, 1)
                end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                closing = balance + card * sum(r["amount"] for r in rows if r["file"] == file and start <= r["date"] <= end)
                out.writerow([ACCOUNTS[file], start, end, f"{balance:.2f}", f"{closing:.2f}"])
                balance = closing


def generate(folder, seed=2026):
    rng = random.Random(seed)
    rows = make_transactions(rng)
    write_files(plant_errors(rows, rng), folder)
    write_statements(rows, folder)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", default="data/sample")
    p.add_argument("--seed", type=int, default=2026)
    a = p.parse_args()
    generate(a.out, a.seed)
