---
name: data-quality
description: Decide whether a data set can be trusted before analyzing it, by checking sample size, age and source. Use when someone shares a CSV, asks if data is good enough, or is about to draw conclusions from new data.
---

# Data quality check

Three questions, chosen by Eduardo, to answer before trusting any data set. Do this before charts or conclusions.

## 1. Run the script

```
python .claude/skills/data-quality/scripts/check_data.py FILE.csv [--date COLUMN] [--group COLUMN] [--max-age DAYS]
```

It measures sample size and age. It cannot judge the source.

- Use `--group` for the column the conclusion will compare, such as category or machine.
- Set `--max-age` from the question. Spending habits may hold for a year, prices for weeks.
- If the script picks the wrong date column, name it with `--date`.

## 2. Judge the three checks

**Sample size.** Is there enough data for this question, in every group being compared? A large file can still hold a group with four rows. The default minimum of 30 rows per group is a rule of thumb, not proof.

**Age and period.** Does the data cover the time the question is about? Look for old data, missing weeks, and partial seasons. A summer-only file can't describe a year.

**Source.** Who made it, how, and why? Ask if it isn't stated. Never guess. Prefer records made automatically at the time over ones typed in later. Say plainly if the data is invented, sampled or already edited.

## 3. Give a verdict

Reply with one line per check, each marked **pass**, **caution** or **fail**, with the number behind it. Then give one verdict:

- **Trust it:** all three pass.
- **Use with limits:** any caution. Say which conclusions are safe and which are not.
- **Don't use it yet:** any fail. Say what would fix it.

An unknown source is at least a caution. Never raise a verdict because the numbers look tidy.
