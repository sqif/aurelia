"""The charts for Overview and Findings, in the warm café colours. They draw figures and calculate none."""

import pandas as pd
import plotly.graph_objects as go

from aurelia.overview import DASH, money, number, percent

BACKGROUND = "#FBF6EE"  # cream
TEXT = "#3B2A1E"  # dark brown
GRID = "#E6D9C6"
COFFEE = "#8B5A2B"  # profit
CARAMEL = "#B0701F"  # margin
ROAST = "#6F4E37"  # sales
PALE = "#C9B08F"  # bars shown only for comparison


def _style(figure, height):
    figure.update_layout(
        height=height, margin={"l": 10, "r": 10, "t": 10, "b": 10},
        paper_bgcolor=BACKGROUND, plot_bgcolor=BACKGROUND, font={"color": TEXT}, showlegend=False,
        bargap=0.25, barcornerradius=4, hoverlabel={"bgcolor": "#FFFFFF", "font": {"color": TEXT}},
    )
    figure.update_xaxes(gridcolor=GRID, zerolinecolor=TEXT, automargin=True)
    figure.update_yaxes(gridcolor=GRID, zerolinecolor=TEXT, automargin=True)
    return figure


def _hover(table):
    """The text for each figure, so hover labels show a dash and never 0 or NaN."""
    return [[money(r.net_sales), money(r.item_cost), money(r.gross_profit), percent(r.margin_pct)]
            for r in table.itertuples()]


HOVER = ("Net sales: %{customdata[0]}<br>Item cost: %{customdata[1]}<br>"
         "Gross profit: %{customdata[2]}<br>Margin: %{customdata[3]}<extra></extra>")


def profit_by_month(months, operating=None):
    """Gross profit for each month, with operating profit beside it when it is given."""
    labels = list(months.index.strftime("%b %Y"))
    figure = go.Figure(go.Bar(x=labels, y=list(months["gross_profit"]), marker_color=COFFEE, name="Gross profit",
                              customdata=_hover(months), hovertemplate="<b>%{x}</b><br>" + HOVER))
    for label, value in zip(labels, months["gross_profit"]):
        if pd.isna(value):
            figure.add_annotation(x=label, y=0, text=DASH, showarrow=False, yshift=10)
    if operating is not None:
        values = list(operating["operating_profit"].reindex(months.index))
        figure.add_bar(x=labels, y=values, marker_color=CARAMEL, name="Operating profit",
                       text=[DASH if pd.isna(v) else "" for v in values], textposition="outside",
                       customdata=[money(v) for v in values],
                       hovertemplate="<b>%{x}</b><br>Operating profit: %{customdata}<extra></extra>")
    figure.update_xaxes(type="category", showgrid=False)
    figure.update_yaxes(title_text="Profit (AED)" if operating is not None else "Gross profit (AED)",
                        tickformat=",")
    _style(figure, 360)
    if operating is not None:
        figure.update_layout(showlegend=True, barmode="group", margin={"t": 40},
                             legend={"orientation": "h", "y": 1.12, "x": 0})
    return figure


def where_money_went(figures):
    """Net sales, less each cost in turn, leaving operating profit. Needs every figure."""
    labels = ["Net sales", "Item cost", "Expenses", "Wages", "Wasted stock", "Operating profit"]
    costs = [figures[k] for k in ("item_cost", "expenses", "wages", "waste")]
    shown = [figures["net_sales"], *costs, figures["operating_profit"]]
    figure = go.Figure(go.Waterfall(
        x=labels, y=[figures["net_sales"], *[-c for c in costs], figures["operating_profit"]],
        measure=["absolute", "relative", "relative", "relative", "relative", "absolute"],
        text=[f"AED {v:,.0f}" for v in shown], textposition="outside", textangle=0, cliponaxis=False,
        hovertemplate="%{x}: %{text}<extra></extra>",
        decreasing={"marker": {"color": PALE}}, increasing={"marker": {"color": ROAST}},
        totals={"marker": {"color": COFFEE}}, connector={"line": {"color": GRID}}))
    figure.update_xaxes(type="category", showgrid=False)
    top, bottom = max(figures["net_sales"], 1), min(figures["operating_profit"], 0)
    # Room above and below, so the small bars near zero can carry their labels.
    figure.update_yaxes(title_text="AED", tickformat=",", range=[bottom - 0.1 * top, 1.1 * top], zeroline=False)
    _style(figure, 400)
    figure.update_layout(margin={"t": 30})
    return figure


def _by_product(products, names, column, colour, axis, tickformat):
    # Both product charts use the same order: most gross profit at the top.
    table = products.sort_values("gross_profit", ascending=True, na_position="first")
    labels = [names[i] for i in table.index]
    figure = go.Figure(go.Bar(x=list(table[column]), y=labels, orientation="h", marker_color=colour,
                              customdata=_hover(table), hovertemplate="<b>%{y}</b><br>" + HOVER))
    for label, value in zip(labels, table[column]):
        if pd.isna(value):
            figure.add_annotation(x=0, y=label, text=DASH, showarrow=False, xshift=10)
    figure.update_yaxes(type="category")
    figure.update_xaxes(title_text=axis, tickformat=tickformat)
    return _style(figure, max(240, 34 * len(table) + 80))


def profit_by_product(products, names):
    return _by_product(products, names, "gross_profit", COFFEE, "Gross profit (AED)", ",")


def margin_by_product(products, names):
    return _by_product(products, names, "margin_pct", CARAMEL, "Margin (%)", None)


def sales_by_day(days):
    figure = go.Figure(go.Bar(x=list(days.index), y=list(days["net_sales"]), marker_color=ROAST,
                              customdata=_hover(days), hovertemplate="<b>%{x|%a %d %b %Y}</b><br>" + HOVER))
    figure.update_yaxes(title_text="Net sales (AED)", tickformat=",")
    _style(figure, 360)
    figure.update_layout(bargap=0.1, barcornerradius=0)
    return figure


def evidence(bars):
    """The evidence chart of one finding. The bars it is about are darker."""
    colours = [COFFEE if label in bars.marked else PALE for label in bars.labels]
    figure = go.Figure(go.Bar(x=list(bars.labels), y=list(bars.values), marker_color=colours,
                              text=[number(v, bars.axis) for v in bars.values], textposition="outside",
                              cliponaxis=False, hovertemplate="%{x}: %{text}<extra></extra>"))
    figure.update_xaxes(type="category", showgrid=False)
    figure.update_yaxes(title_text=bars.axis, tickformat=",")
    _style(figure, 320)
    figure.update_layout(margin={"t": 30})
    return figure
