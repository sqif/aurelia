"""The "Overview" screen: key figures and charts. It does no maths of its own."""

import streamlit as st

from aurelia import charts, overview
from screens import shared


def chart(title, figure):
    st.subheader(title)
    st.plotly_chart(figure, theme=None, config={"displayModeBar": False})


def table(figures, columns):
    """The same numbers as a table, for anyone who would rather read them."""
    shown = figures[list(columns)].copy()
    for column in shown:
        shown[column] = shown[column].map(overview.percent if column == "margin_pct" else overview.money)
    return shown.rename(columns=columns)


COLUMNS = {"net_sales": "Net sales", "item_cost": "Item cost",
           "gross_profit": "Gross profit", "margin_pct": "Margin"}

st.title("Overview")

chosen = shared.choose_data(needs_costs=True)
lines = chosen.lines

# Filters: they change everything below together.
names = overview.product_names(lines, chosen.costs)
first, last = lines["sold_at"].min().date(), lines["sold_at"].max().date()
left, right = st.columns(2)
picked = left.date_input("Date range", (first, last), min_value=first, max_value=last, format="DD/MM/YYYY")
products = right.multiselect("Products", list(names), format_func=names.get, placeholder="All products")
if len(picked) == 1:
    st.info("Now pick the last day of the range.")
    st.stop()
start, end = picked or (first, last)

view = overview.figures(lines, start, end, products)
total = view.total
cards = [*st.columns(2), *st.columns(2)]  # two per row, so long amounts are never cut off
cards[0].metric("Net sales", overview.money(total["net_sales"]), help="Sales without VAT.")
cards[1].metric("Item cost", overview.money(total["item_cost"]), help="What the items sold cost to make.")
cards[2].metric("Gross profit", overview.money(total["gross_profit"]), help="Net sales minus item cost.")
cards[3].metric("Margin", overview.percent(total["margin_pct"]), help="Gross profit as a share of net sales.")
st.caption("Before rent, wages and other expenses.")
note = overview.coverage_note(total["profit_covers_pct"])
if note:
    st.caption(note)

if not view.rows:
    st.info("No sales match these filters.")
    st.stop()

chart("Profit by month", charts.profit_by_month(view.months))
st.caption("A month is only partly counted if the date range starts or ends inside it.")
with st.expander("Monthly figures as a table"):
    months = table(view.months, COLUMNS)
    months.index = months.index.strftime("%b %Y")
    st.dataframe(months)

chart("Profit by product", charts.profit_by_product(view.products, names))
chart("Margin by product", charts.margin_by_product(view.products, names))
with st.expander("Product figures as a table"):
    st.dataframe(table(view.products.rename(index=names), COLUMNS))

chart("Sales by day", charts.sales_by_day(view.days))
with st.expander("Daily figures as a table"):
    days = table(view.days, COLUMNS)
    days.index = days.index.strftime("%Y-%m-%d")
    st.dataframe(days)
