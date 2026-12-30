# Finance analyzer spec

*Initial plan, approved December 30, 2026. Kept unchanged for the final report.*

Dec 29, 2026 · Eduardo

The finance analyzer turns messy bank and card CSVs into clean data, then uses process engineering methods to show where money goes and which spending is unusual. A live demo, a GitHub repo and two resume bullets are due Jan 11, 2027.

## Version 1

Built in Python with pandas and Streamlit, using about a year of made-up transactions.

1. **Import** bank and card CSVs with different column names and date formats.
2. **Clean** duplicates, bad dates, wrong signs and messy merchant names, logging every change.
3. **Categorize** with editable merchant rules; anything unmatched is flagged for review.
4. **Show** one dashboard: budget against actual, upcoming bills, savings rate, a Pareto chart of categories and a control chart of weekly spending.

**Left out:** logins, bank connections, investment tracking and forecasting. Real statements stay on Eduardo’s computer, and no Intel data is used.

## Done means

- The cleaner fixes or flags at least 95% of the errors planted in the test data, and the README reports the real figure.
- At least 90% of transactions get the right category.
- The control chart flags every planted spending spike, and false alarms are counted.
- A stranger can use the demo link without instructions.
- Eduardo can explain the cleaning rules and both charts without notes.

## Claude tools

The showcase is one data-quality skill Eduardo writes, plus a log of decisions and corrections. Each plugin is used at one step, to save usage.

| Tool | Used for | Decision |
| --- | --- | --- |
| [Grill me](https://github.com/mattpocock/skills) | Settling this spec | Done |
| [Playwright](https://claude.com/marketplace/plugins/playwright) | Testing the dashboard in a real browser | Use |
| [Impeccable](https://claudemarketplaces.com/plugins/pbakaus-impeccable) | One design review of the dashboard | Use once |
| Marketing skills | README and launch post | Use at the end |
| [ClauDex](https://github.com/hamza-ali-shahjahan/claudex) | Having OpenAI’s Codex review Claude’s code | Skipped |
| Caveman | Shorter replies | Optional |

## Schedule

| By | Milestone |
| --- | --- |
| Dec 31 | GitHub account and empty repo ready |
| Jan 3 | Made-up data, import and cleaning work |
| Jan 6 | Categories, dashboard and data-quality skill work |
| Jan 8 | Build done, tested and live on [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud) (free) |
| Jan 11 | README, code walkthrough and resume bullets finished |

If time runs short, cut Caveman and the launch post first. The demo sleeps after 12 hours without visitors, so open it before sharing the link.
