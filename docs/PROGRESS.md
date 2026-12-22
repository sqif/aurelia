# Progress

**Now:** step 2 is finished (2026-12-23).
**Next:** step 3, on **Opus 5.6, High**.

## Done
| Step | Result | Date |
|---|---|---|
| Interview | Decisions saved in `BRIEF.md`, Part 2 | 2026-12-23 |
| 1 Plan | `PLAN.md` written and agreed. Tools chosen: Streamlit, pandas, Plotly, pytest | 2026-12-23 |
| 2 Data and upload | All six fake files made. "Your data" screen loads sales and item costs and flags missing data. 33 tests pass | 2026-12-23 |

## The fake café (my choices)
- **Creekside Coffee**, Dubai. Open 07:00 to 22:00 every day.
- Prices in AED, VAT included: Espresso 12, Flat White 19, Latte 20, Spanish Latte 22, Iced Americano 17, Karak Chai 7, Fresh Orange Juice 20, Butter Croissant 14, Za'atar Manakish 15, Avocado Toast 32, Chicken Halloumi Sandwich 29, Date Cake 24.
- Data covers 1 January to 30 November 2026.

## What exists now
| File | What it does |
|---|---|
| `app.py`, `screens/your_data.py` | The app and its first screen |
| `aurelia/load.py` | Reads a CSV and matches column names |
| `aurelia/checks.py` | Missing-data checks. `check_sales` and `check_item_costs` return the clean table, rows set aside and messages |
| `aurelia/settings.py` | Uploads are off unless `local_settings.toml` says on |
| `tests/` | 33 tests |

**For step 3:** write `aurelia/calculate.py`. Feed it `result.clean` from the checks (dates and numbers are already converted). A sale's cost is the newest `effective_from` on or before the sale date; a sale with no cost stays out of profit. Refunds are negative quantities.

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
