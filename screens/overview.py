"""The "Overview" screen: key figures and charts. It does no maths of its own."""

import streamlit as st

from aurelia import calculate, charts, checks, overview, sample, settings


@st.cache_data
def sample_results():
    return sample.load_sample()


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

# Which data? The public copy only ever shows the fake café.
use_own = settings.uploads_allowed() and st.session_state.get("use_own", False)
if use_own:
    own = st.session_state.get("own", {})
    sales, costs = own.get("sales"), own.get("item_costs")
else:
    sales, costs = sample_results()

if not use_own or (sales and sales.can_continue and sample.looks_fake(sales.clean)):
    st.warning(sample.FAKE_LABEL)
    vat = calculate.DEFAULT_VAT_PERCENT
else:
    vat = settings.vat_percent()

if not (sales and costs and sales.can_continue and costs.can_continue):
    st.info("Both sales.csv and item_costs.csv are needed, without a Stop message. "
            "Upload them on the **Your data** screen.")
    st.stop()

try:
    lines = calculate.line_figures(sales.clean, costs.clean, vat)
except ValueError as error:
    st.error(f"**Stop.** {error} Check vat_percent in local_settings.toml.")
    st.stop()

warnings = [i for i in sales.issues + costs.issues + checks.check_together(sales.clean, costs.clean)[0]
            if i.level == "Warning"]
if warnings:
    st.warning("**Missing or incomplete data** (about the whole files, whatever the filters say)\n\n"
               + "\n".join(f"- {i.message}" for i in warnings))

# Filters: they change everything below together.
names = overview.product_names(lines, costs.clean)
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
