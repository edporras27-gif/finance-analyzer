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

## Corrections

| Date | What went wrong | How it was found | Fix |
| --- | --- | --- | --- |
| 2026-12-30 | Claude's merchant rule missed "IN N OUT" written with spaces, so 11 names were wrong | The scorer compared names with the answers | Rule now accepts spaces or hyphens |
