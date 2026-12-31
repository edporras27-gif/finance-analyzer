# Decision log

Who decided what, and why. "Claude" entries are proposals Eduardo can overturn.

| Date | Decision | By | Why |
| --- | --- | --- | --- |
| 2026-12-29 | Build a data analytics project on spending, not a budgeting app | Eduardo, on Claude's suggestion | Fits industrial engineering, and few budget apps do it |
| 2026-12-29 | Use Python, pandas and Streamlit | Eduardo, on Claude's suggestion | Common in data analytics and quick to demo |
| 2026-12-29 | Publish only invented data, and nothing from Intel | Eduardo, on Claude's suggestion | Privacy and confidentiality |
| 2026-12-30 | Use Playwright and Impeccable, skip ClauDex | Eduardo | ClauDex needs a ChatGPT subscription, which Eduardo doesn't have |
| 2026-12-30 | Model the data on Wells Fargo, Amex Gold, Discover, Amex savings and Schwab | Eduardo | Matches accounts a real user has |
| 2026-12-30 | Show Schwab only as money moved to investments | Eduardo, on Claude's suggestion | The spec leaves out investment tracking |
| 2026-12-30 | Keep the assumed Amex savings layout for the demo | Eduardo | Good enough for a demo that uses invented data |
| 2026-12-30 | Fix what the data proves, flag what it only suggests | Claude | Deleting a real purchase is worse than asking about it |
| 2026-12-30 | Mark card payments and savings moves as transfers | Claude | They appear in two files and would be counted twice |
| 2026-12-30 | Check statement balances and learn new shops | Eduardo, from Claude's options | Wants a fully automated process, with no filtering by hand |
| 2026-12-30 | Correct a flagged row only when exactly one combination makes the statement balance | Claude | Keeps the process automatic without guessing |
| 2026-12-30 | Use medians for the control chart, and leave fixed bills out | Claude | Big purchases would stretch the limit that should catch them, and rent would hide everyday changes |
| 2026-12-30 | Plot shares and the running total on one percent axis in the Pareto chart | Claude | Two different axes on one chart are easy to misread |
| 2026-12-30 | Build the data-quality skill on sample size, age and source | Eduardo | The three things Eduardo checks before trusting a data set |
| 2026-12-30 | Let a script measure size and age, but leave the source to a person | Claude | A file can't prove where it came from |
| 2026-12-30 | Make the demo public and keep the code private for now | Eduardo, on Claude's suggestion | Recruiters need to open it without an account |

## Corrections

| Date | What went wrong | How it was found | Fix |
| --- | --- | --- | --- |
| 2026-12-30 | Claude's merchant rule missed "IN N OUT" written with spaces, so 11 names were wrong | The scorer compared names with the answers | Rule now accepts spaces or hyphens |
| 2026-12-30 | Bad dates near a month's end were placed in the wrong statement, so up to 4 of 48 did not balance | Scoring 20 generated years | The date now goes to the statement that balances |
| 2026-12-30 | Budget labels overlapped the budget marks, and one was cut off on phones | Playwright screenshots | Labels moved past the marks |
| 2026-12-30 | Headings skipped a level, which confuses screen readers | Impeccable's design checker | Heading levels fixed |
| 2026-12-30 | The live demo was hidden from visitors | Opening the link signed out | Eduardo made the app public |
| 2026-12-30 | The skill's script crashed on files with a gap in the dates | Its own test | Rows are renumbered before the gap is measured |
