# Progress

**Now:** step 4 is built and tested (2026-12-25).
**Next:** step 5, on **Opus 5.6, High**.

**Not done:** my own hand calculation. Claude worked the example out by hand instead, before running it. To check it myself, see the table at the top of `tests/test_hand_example.py`.

## Done
| Step | Result | Date |
|---|---|---|
| Interview | Decisions saved in `BRIEF.md`, Part 2 | 2026-12-23 |
| 1 Plan | `PLAN.md` written and agreed. Tools chosen: Streamlit, pandas, Plotly, pytest | 2026-12-23 |
| 2 Data and upload | All six fake files made. "Your data" screen loads sales and item costs and flags missing data. 33 tests pass | 2026-12-23 |
| 3 Calculations | `calculate.py` gives net sales, VAT, item cost, gross profit and margin. It matches a hand calculation done by Claude, not by me. 59 tests pass | 2026-12-24 |
| 4 Dashboard | Overview screen with key figures, four charts, date and product filters. Chart figures equal step 3 figures. 69 tests pass | 2026-12-25 |

## The fake café (my choices)
- **Creekside Coffee**, Dubai. Open 07:00 to 22:00 every day.
- Prices in AED, VAT included: Espresso 12, Flat White 19, Latte 20, Spanish Latte 22, Iced Americano 17, Karak Chai 7, Fresh Orange Juice 20, Butter Croissant 14, Za'atar Manakish 15, Avocado Toast 32, Chicken Halloumi Sandwich 29, Date Cake 24.
- Data covers 1 January to 30 November 2026.

## What exists now
| File | What it does |
|---|---|
| `app.py`, `screens/your_data.py` | The app and its first screen |
| `screens/overview.py` | Key figures, charts and filters |
| `aurelia/overview.py`, `aurelia/charts.py` | Filtering and formatting, and the Plotly charts. No maths |
| `aurelia/sample.py` | Loads the fake café and recognises copies of it |
| `aurelia/load.py` | Reads a CSV and matches column names |
| `aurelia/checks.py` | Missing-data checks. `check_sales` and `check_item_costs` return the clean table, rows set aside and messages |
| `aurelia/settings.py` | Uploads are off unless `local_settings.toml` says on. Also holds the VAT rate (5% unless changed) |
| `aurelia/calculate.py` | Every financial figure, in total and by product, day and month |
| `show_figures.py` | Prints the fake café's figures in the terminal |
| `tests/` | 69 tests |

**For step 5:** get lines with `line_figures` once, then use `total`, `by_product`, `by_day` or `by_month`. Do no maths in the screens. The fake café always uses 5% VAT; use `settings.vat_percent()` only for the owner's own files. An empty figure (NaN) means "cannot be calculated": show it as a dash, never as 0. Always show "Before rent, wages and other expenses". The Overview reads the owner's files from `st.session_state["own"]` when `use_own` is set.

## Looks (my choices, step 4)
- Warm café style: cream background, coffee-brown and caramel charts (set in `.streamlit/config.toml` and `aurelia/charts.py`).
- Overview is one scrolling page: filters, key figures, then charts.

## Rules set in step 3
- A refund takes back the sale but not the item's cost, because a refunded coffee was still made and usually cannot be sold again (my decision, 2026-12-24).
- Margin uses only sales that have a cost, and is empty when those net sales are zero or less.
- "Profit covers" ignores the minus sign on refunds, so it stays between 0% and 100%.

## Rules set in step 2 (change any you disagree with)
- A sales row that is exactly repeated is counted once; the extra copy is set aside.
- A cost of zero or less is set aside, not used.
- Two different costs for one product on one date: both are set aside.
- Dates in the future are set aside.

## Before publishing (step 10)
- Git uses a placeholder name and email. Set your own before the project goes to GitHub.

## Rules for every session
- Do not open `fake_data_maker/` in steps 3 to 8. It is for step 9.
- Ask me about looks, business rules, the fake café and technical tools. Decide the rest and tell me.
- If Sonnet fails to fix the same bug twice, tell me to switch to Opus 5.6 on High.
- End each step by updating this file and `LEARNING.md`.
