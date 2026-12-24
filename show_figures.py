"""Prints the fake café's profit figures. Run it with:  python show_figures.py

It only shows figures. All the maths is in aurelia/calculate.py.
"""

from aurelia import calculate, sample

def sample_lines():
    """Every sample sale with its figures, and the item costs table."""
    sales, costs = sample.load_sample()
    return calculate.line_figures(sales.clean, costs.clean), costs.clean


def main():
    lines, costs = sample_lines()
    total = calculate.total(lines)
    print("FAKE DATA: this cafe does not exist. All amounts in AED.\n")
    print(f"Net sales     {total['net_sales']:>14,.2f}")
    print(f"VAT           {total['vat']:>14,.2f}")
    print(f"Item cost     {total['item_cost']:>14,.2f}")
    print(f"Gross profit  {total['gross_profit']:>14,.2f}")
    print(f"Margin        {total['margin_pct']:>13.1f}%")
    print(f"Profit covers {total['profit_covers_pct']:>13.1f}% of net sales")
    print("\nBefore rent, wages and other expenses.\n")

    names = costs.sort_values("effective_from").groupby("product_id")["product_name"].last()
    columns = ["net_sales", "item_cost", "gross_profit", "margin_pct"]
    products = calculate.by_product(lines)[columns].rename(index=names)
    months = calculate.by_month(lines)[columns]
    months.index = months.index.strftime("%Y-%m")
    for table in (products, months):
        print(table.to_string(float_format="{:,.2f}".format), "\n")


if __name__ == "__main__":
    main()
