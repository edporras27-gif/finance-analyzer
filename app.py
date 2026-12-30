"""Finance analyzer dashboard. Run with: streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from finance_analyzer import analyze
from finance_analyzer.categorize import load_learned
from finance_analyzer.importers import read_files, read_folder, read_statements
from finance_analyzer.pipeline import run

st.set_page_config(page_title="Finance analyzer", layout="wide")
DARK = st.context.theme.type == "dark"
BLUE, RED = ("#338ced", "#eb6263") if DARK else ("#257de0", "#dc3c3d")
INK, MUTED, GRID, SURFACE = ("#efefef", "#9c9c9c", "#333333", "#191919") if DARK else ("#191919", "#666666", "#e6e6e6", "#ffffff")
PLAIN = {"displayModeBar": False}


@st.cache_data
def load_sample():
    raw, statements = read_folder("data/sample")
    return len(raw), *run(raw, statements, load_learned())[:3]


def load_uploads(files, statements):
    raw = read_files(files)
    return len(raw), *run(raw, read_statements(statements) if statements else None, load_learned())[:3]


def style(fig, height):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=12, b=0), showlegend=False, bargap=0.35,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=MUTED, size=13),
                      hoverlabel=dict(bgcolor=SURFACE, font_color=INK, bordercolor=GRID))
    fig.update_xaxes(showgrid=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def say(text):
    st.write(text.replace("$", r"\$"))  # a bare $ starts a formula in Streamlit


def money(x):
    return f"-${-x:,.0f}" if round(x) < 0 else f"${x:,.0f}"


# ---------- Data ----------
top, source = st.columns([4, 1], vertical_alignment="bottom")
top.title("Finance analyzer")
with source.popover("Use your own files", width="stretch"):
    st.write("Upload CSVs from Wells Fargo checking, Amex or Discover.")
    st.warning("Run the app on your own computer for real statements. Don't upload them to a public demo.")
    files = st.file_uploader("Transactions", type="csv", accept_multiple_files=True)
    balances = st.file_uploader("Statement balances (optional)", type="csv",
                                help="Columns: account, start, end, opening_balance, closing_balance")
try:
    imported, table, log, report = load_uploads(files, balances) if files else load_sample()
except (ValueError, KeyError, AttributeError) as e:
    st.error(f"Couldn't read those files. {e}")
    st.stop()
if table.date.isna().all() or analyze.spending(table).empty:
    st.error("No dated spending was found in those files.")
    st.stop()
st.caption(("Your files" if files else "Invented sample data") +
           f": {imported} rows from {table.account.nunique()} accounts, {table.date.min():%b %Y} to {table.date.max():%b %Y}.")

# ---------- One month ----------
months = analyze.monthly(table)
month = st.selectbox("Month", months.index[::-1], format_func=lambda m: m.strftime("%B %Y"), width=220)
now, plan = months.loc[month], analyze.budget(table, month)
a, b, c, d = st.columns(4)
a.metric("Income", money(now.income))
b.metric("Spending", money(now.spent))
c.metric("Savings rate", "No income" if pd.isna(now.savings_rate) else f"{now.savings_rate:.0%}",
         help="Income left after spending, as a share of income.")
d.metric("Left in budget", money(plan.left.sum()))

left, right = st.columns(2, gap="large")
with left:
    over = plan[plan.left < -0.5]
    st.header("Budget against actual")
    say("Over budget: " + ", ".join(f"{c} by {money(-r.left)}" for c, r in over.iterrows()) + "."
             if len(over) else "Every category is within budget.")
    shown = plan[::-1]
    fig = go.Figure(go.Bar(
        y=shown.index, x=shown.actual, orientation="h", width=0.55, marker=dict(color=BLUE, cornerradius=4),
        customdata=shown[["budget", "left"]], hovertemplate="%{y}<br>Spent $%{x:,.2f}<br>Budget $%{customdata[0]:,.0f}<br>Left $%{customdata[1]:,.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(y=shown.index, x=shown.budget, mode="markers", hoverinfo="skip",
                             marker=dict(symbol="line-ns", size=20, line=dict(width=2, color=INK))))
    for name, r in shown.iterrows():
        fig.add_annotation(y=name, x=max(r.actual, r.budget), text=f"{money(r.actual)} of {money(r.budget)}",
                           showarrow=False, xanchor="left", xshift=8, font_color=INK)
    fig.update_xaxes(showticklabels=False, range=[0, max(shown.actual.max(), shown.budget.max()) * 1.55])
    st.plotly_chart(style(fig, 340).update_yaxes(showgrid=False), config=PLAIN, key="budget")
    st.caption("Bars show spending. The upright mark is the monthly budget.")
with right:
    due = analyze.bills(table)
    st.header("Upcoming bills")
    if due.empty:
        say("No monthly bills are expected in the 30 days after your latest transaction.")
    else:
        say(f"{money(due.expected.sum())} expected in the 30 days after {table.date.max():%B} {table.date.max().day}.")
        st.dataframe(due, hide_index=True, width="stretch", column_config={
            "due": st.column_config.DateColumn("Due", format="MMM D"), "bill": "Bill", "category": "Category",
            "expected": st.column_config.NumberColumn("Expected", format="$%.2f")})

# ---------- Whole period ----------
st.header("Unusual weeks")
weeks, centre, limit = analyze.control_chart(table)
odd = weeks[weeks.unusual]
say(f"{len(odd)} of {len(weeks)} weeks went over the control limit. " +
         (" ".join(f"{i:%b} {i.day}: {r.biggest} ({money(r.biggest_amount)})." for i, r in odd.iterrows()) if len(odd) else ""))
fig = go.Figure()
for y, name in [(centre, "Typical week"), (limit, "Control limit")]:
    fig.add_hline(y=y, line=dict(color=MUTED, width=1.5, dash="6px,4px"),
                  annotation=dict(text=f"{name} {money(y)}", font_color=MUTED), annotation_position="top left")
fig.add_trace(go.Scatter(
    x=weeks.index, y=weeks.spent, mode="lines+markers", line=dict(color=BLUE, width=2),
    marker=dict(opacity=1, size=[12 if u else 8 for u in weeks.unusual], color=[RED if u else BLUE for u in weeks.unusual],
                symbol=["diamond" if u else "circle" for u in weeks.unusual], line=dict(width=2, color=SURFACE)),
    customdata=weeks[["biggest", "biggest_amount"]],
    hovertemplate="Week of %{x|%b %-d, %Y}<br>Spent $%{y:,.0f}<br>Largest: %{customdata[0]}, $%{customdata[1]:,.0f}<extra></extra>"))
fig.update_yaxes(tickformat="$,.0f", rangemode="tozero")
fig.update_xaxes(tickformat="%b %Y", nticks=8)
st.plotly_chart(style(fig, 340), config=PLAIN, key="control")
st.caption("Everyday spending per week, without housing, utilities, insurance or subscriptions. Red diamonds are over the limit.")

left, right = st.columns(2, gap="large")
with left:
    p = analyze.pareto(table)
    most = int((p.running < 0.8).sum()) + 1
    st.header("Where the money goes")
    say(f"{most} of {len(p)} categories make up {p.running.iloc[most - 1]:.0%} of spending.")
    fig = go.Figure(go.Bar(x=p.index, y=p.share, width=0.55, marker=dict(color=BLUE, cornerradius=4), customdata=p[["spent"]],
                           hovertemplate="%{x}<br>%{y:.1%} of spending<br>$%{customdata[0]:,.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=p.index, y=p.running, mode="lines+markers", line=dict(color=MUTED, width=2),
                             marker=dict(size=8, line=dict(width=2, color=SURFACE)),
                             hovertemplate="Up to %{x}: %{y:.0%}<extra></extra>"))
    fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
    st.plotly_chart(style(fig, 340), config=PLAIN, key="pareto")
    st.caption("Bars show each category's share. The line is the running total.")
with right:
    st.header("Savings")
    say(f"{money(months.set_aside.sum())} moved to savings and Schwab. Income beat spending "
             f"in {int((months.income > months.spent).sum())} of {len(months)} months.")
    net = months.income - months.spent
    fig = go.Figure(go.Bar(x=months.index.to_timestamp(), y=net, width=86400000 * 16, marker=dict(
        color=[BLUE if v >= 0 else RED for v in net], cornerradius=4),
        hovertemplate="%{x|%B %Y}<br>Income minus spending: $%{y:,.0f}<extra></extra>"))
    fig.update_yaxes(tickformat="$,.0f")
    fig.update_xaxes(tickformat="%b %Y", nticks=7)
    st.plotly_chart(style(fig, 340), config=PLAIN, key="savings")
    st.caption("Income minus spending. Red months spent more than they earned.")

# ---------- Trust ----------
st.header("How the data was cleaned")
done = log[log.action.isin(["fixed", "removed", "estimated"])]
text = f"{len(done)} rows were corrected automatically and {(table.review != '').sum()} still need a look."
if report is not None:
    text += f" {report.balanced.sum()} of {len(report)} statements match their closing balance to the cent."
say(text)
words = {"date_format": "Date format", "impossible_date": "Impossible date", "amount_format": "Amount format",
         "duplicate": "Duplicate", "possible_duplicate": "Duplicate", "possible_wrong_sign": "Wrong sign"}
counts = done.issue.map(words).value_counts()
st.dataframe(pd.DataFrame({"Problem": counts.index, "Rows corrected": counts.values}), hide_index=True, width=360)
with st.expander("Every change"):
    st.dataframe(log, hide_index=True, width="stretch")
with st.expander("Every transaction"):
    st.dataframe(table.drop(columns=["other_date", "bank_category", "is_transfer"]), hide_index=True, width="stretch", column_config={
        "date": st.column_config.DateColumn("date", format="YYYY-MM-DD"), "amount": st.column_config.NumberColumn("amount", format="$%.2f")})
st.download_button("Download clean transactions", table.to_csv(index=False), "transactions.csv", "text/csv")
