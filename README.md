# Finance analyzer

**[Open the live demo](https://finance-analyzer-eduardoporras.streamlit.app/)**. If it is asleep, click the button to wake it.

Cleans messy bank and card CSVs into one table, so spending can be studied the way an engineer studies a process.

![The dashboard](docs/dashboard.png)

**Status:** the pipeline, dashboard, live demo and data-quality skill work. Read the [project report](docs/report.pdf), the [initial plan](docs/initial-spec.md) and the [decision log](DECISIONS.md).

All data in this repo is invented. Real statements belong in `private/`, which Git ignores.

## Results

| Check | Sample data | 40 other generated years (average) |
| --- | --- | --- |
| Planted errors corrected with no help | 60 of 60 | 57.8 of 60 |
| Planted errors corrected or flagged | 60 of 60 | 59.7 of 60 |
| Good rows lost | 0 | 0 |
| Statements that match to the cent | 48 of 48 | 47.9 of 48 |
| Transactions in the right category | 99.9% | 99.3% |
| Spending spikes found | 4 of 4 | 158 of 160 in total |
| False alarms on the control chart | 0 of 52 weeks | 11 of 2,080 weeks in total |

**Read these with care.** The same author wrote the errors and the cleaner, so these numbers show that the rules work as designed. They do not predict accuracy on real statements. Without statement balances, repeats and wrong signs are flagged instead of corrected.

## The data-quality skill

`.claude/skills/data-quality` is a Claude Code skill that decides whether a data set can be trusted before anyone analyzes it. It asks the three questions Eduardo asks first: is the sample big enough, is it recent enough for the question, and where did it come from? A script measures size and age. The source always needs a human answer.

On this project's own data, the verdict is **use with limits**: the dates are recent, but Travel has only 2 rows and the data is invented. In Claude Code, type `/data-quality` and name a CSV.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

For your own files, put them in `private/` and run `python -m finance_analyzer.pipeline private`. To settle flagged rows automatically, add a `statements.csv` laid out like the one in `data/sample`.

To test: `pip install -r requirements-dev.txt`, then `python -m pytest`.

## How it works

1. **Import** (`importers.py`) recognizes each bank's layout and builds one table.
2. **Clean** (`clean.py`) fixes what the data proves, flags what it only suggests, and logs both.
3. **Reconcile** (`reconcile.py`) is a mass balance: opening balance plus transactions must equal the closing balance. If exactly one combination of flagged rows closes the gap, it is applied.
4. **Categorize** (`categorize.py`) uses your rules, then shops learned earlier, then the bank's own category.
5. **Analyze** (`analyze.py`) computes the budget, monthly bills, Pareto ranking and control chart.

`generate.py` invents the data, and `evaluate.py` scores the result against the answers.

Supported layouts: Wells Fargo checking, Amex Gold, Discover and Amex savings. The Amex savings layout is an assumption, and the bank category labels in the sample are approximations.
