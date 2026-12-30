# Finance analyzer

Cleans messy bank and card CSVs into one table, so spending can be studied the way an engineer studies a process.

**Status:** import and cleaning work. Categories and the dashboard come next. See the [initial plan](docs/initial-spec.md) and the [decision log](DECISIONS.md).

All data in this repo is invented. Real statements belong in `private/`, which Git ignores.

## Results so far

On 702 invented transactions with 60 planted errors:

| Check | Result |
| --- | --- |
| Planted errors fixed or flagged | 60 of 60 |
| Good rows flagged by mistake | 3 |
| Wrong amounts left unflagged | 0 |

The 3 false alarms are genuine repeat purchases that Discover's file cannot tell apart from duplicates.

**Read these with care.** The same author wrote the errors and the cleaner, so 100% shows that the rules work as designed. It does not predict accuracy on real statements.

## Run it

```
pip install -r requirements.txt
python -m finance_analyzer.generate
python -m finance_analyzer.evaluate
python -m pytest
```

## How it works

1. `generate.py` invents a year of transactions and plants errors, with the answers in `truth.csv`.
2. `importers.py` recognizes each bank's layout and puts every file into one table.
3. `clean.py` fixes what the data proves, flags what it only suggests, and logs both.
4. `evaluate.py` compares the result with the answers.

Supported layouts: Wells Fargo checking, Amex Gold, Discover and Amex savings. The first three follow published descriptions of those exports. The Amex savings layout is an assumption until checked against a real file.
