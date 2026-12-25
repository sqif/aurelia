# AURELIA: the plan (step 1)

Status: **agreed on 2026-12-23.** Nothing is built yet.
Read `BRIEF.md` first. This file says how we will build what the brief asks for.

## 1. The idea in five lines

1. The owner gives AURELIA some CSV files. (A **CSV** is a plain table file that Excel can open and save.)
2. AURELIA checks the files and says what is missing.
3. Ordinary code calculates sales, costs and profit.
4. Fixed checks look for problems and rank them by how much money is involved, showing the evidence.
5. The AI analyst answers questions using only the figures from line 3 and the findings from line 4.

```
 CSV files -> Check -> Calculate -> Find problems -> Screens -> Owner decides
                           |              |
                           +------+-------+
                                  v
                         AI analyst (optional)
                    explains figures, never makes them
```

The AI sits at the side. If it is switched off, everything else still works.

## 2. Tools

| Tool | What it does |
|---|---|
| **Python 3.13** | The programming language. Already on this computer. |
| **pandas** | Works with tables in Python, like Excel driven by code. |
| **Streamlit** | Turns a Python file into a web app. |
| **Plotly** | Draws charts you can hover over and zoom. |
| **pytest** | Runs our tests. A **test** is a small piece of code that checks other code gives the right answer. |
| **Git and GitHub** | Git saves versions of the project. GitHub shows it publicly. |
| **Streamlit Community Cloud** | Free service that puts the app online. |

**Approaches considered**

| Option | Good | Bad |
|---|---|---|
| **Streamlit (my choice)** | One language, least code, free hosting | Less control over looks; the live site sleeps after 12 hours without visitors |
| Flask with web pages | Full control over looks | About three more languages to learn |
| Power BI plus Python | Common in MIS jobs | Hard to add recommendations, approvals and AI chat |

Streamlit won because I can explain every line of a small one-language project. Before a live demo, open the site a few minutes early to wake it.
Source: [Streamlit: manage your app](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).

## 3. What the user sees

A menu on the left with five screens. A "FAKE DATA" label stays visible whenever the fake café is loaded.

```
+----------------+--------------------------------------------------+
| AURELIA        |  FAKE DATA: this café does not exist             |
|                |                                                  |
| 1 Your data    |  Net sales      Gross profit     Margin          |
| 2 Overview  <- |  AED ...        AED ...          ... %           |
| 3 Findings     |                                                  |
| 4 Decisions    |  [ chart: profit by month ]                      |
| 5 Ask AURELIA  |  [ chart: profit by product ]                    |
|                |  Before rent, wages and other expenses           |
+----------------+--------------------------------------------------+
```

| Screen | What it does | Built in step |
|---|---|---|
| Your data | Upload files, match column names, see what is missing | 2 |
| Overview | Key figures and charts, filtered by date and product | 4 |
| Findings | Ranked problems with evidence, Approve and Reject buttons | 5 |
| Decisions | The log of what the owner approved or rejected | 5 |
| Ask AURELIA | The AI analyst | 8 |

This sketch shows content only. I choose the look in steps 4 and 10.

## 4. Data layout

Six files. All six are made in step 2, so nobody has to reopen the answer folder later. The app uses the first two from step 2 and the other four from step 6.
Dates are written `2026-03-15` and money is in AED.

**`sales.csv`**: one row for each product on a receipt

| Column | Example | Notes |
|---|---|---|
| receipt_id | R10452 | Rows with the same id are one purchase |
| sold_at | 2026-03-15 08:42 | Date and time |
| product_id | P03 | Links to `item_costs.csv` |
| quantity | 2 | |
| unit_price_aed | 21.00 | What the customer paid for one, **VAT included** |
| customer_id | C0191 | Optional. Blank for people without a loyalty card |

**`item_costs.csv`**: what each product costs to make

| Column | Example | Notes |
|---|---|---|
| product_id | P03 | |
| product_name | Latte | |
| category | Coffee | |
| unit_cost_aed | 6.00 | Ingredients and packaging for one, **without VAT** |
| effective_from | 2026-01-01 | When this cost started. A new cost gets a new row, so old sales keep their old cost |

**`expenses.csv`**: other bills

| Column | Example | Notes |
|---|---|---|
| expense_date | 2026-03-01 | |
| category | Rent | Not wages or ingredients: those are counted in other files |
| amount_aed | 18000.00 | Without VAT |
| covers | month | `day` or `month`. Monthly bills are shared evenly across the days of that month |

**`inventory.csv`**: stock counts

| Column | Example | Notes |
|---|---|---|
| count_date | 2026-03-15 | |
| stock_item | Milk (litre) | |
| opening_qty, received_qty, used_qty, wasted_qty, closing_qty | 40, 60, 70, 5, 25 | Opening + received - used - wasted should equal closing |
| unit_cost_aed | 5.50 | |

**`customers.csv`**: loyalty members, with no names, phones or emails

| Column | Example |
|---|---|
| customer_id | C0191 |
| joined_on | 2026-02-10 |

**`staff_shifts.csv`**: who worked when

| Column | Example | Notes |
|---|---|---|
| shift_date | 2026-03-15 | The day the shift started |
| staff_id | S04 | No names |
| role | Barista | |
| start_time, end_time | 07:00, 15:00 | |
| hourly_cost_aed | 25.00 | A monthly salary is divided by the hours worked |

How the files connect: `product_id` joins sales to costs, `customer_id` joins sales to customers, and the date joins everything else.

**"Traffic" and "purchases".** We have no door counter, so traffic means the number of receipts. Purchases means the amount spent per receipt. People who walk in and buy nothing are invisible to AURELIA, and the app will say so.

## 5. Missing-data checks (rule 4)

These run before any calculation. Each result has one of three levels:

| Level | Meaning | Examples |
|---|---|---|
| **Stop** | Cannot continue | A required column is missing; the file cannot be read |
| **Warning** | Continues, and the warning follows the results | Days with no sales; blank cells; a product sold but with no cost; repeated rows; unreadable dates |
| **Note** | Worth knowing | An optional file was not given; negative quantities treated as refunds |

- Bad rows are set aside, counted and listed. They are never quietly fixed or deleted.
- A missing cost is **never treated as zero**, because that would make the product look like pure profit. Its sales are left out of the profit figure, and the screen says how much of sales the profit covers.
- If the column names differ, the owner matches them from a drop-down list.
- If a date could be read two ways (03/04/2026), the app asks. It does not guess.

## 6. Calculations (rule 3)

UAE menu prices [must include VAT](https://gulfnews.com/living-in-uae/ask-us/is-vat-already-in-uae-prices-or-added-at-checkout-1.500323158), and that VAT belongs to the government, so we remove it first.

| Figure | How it is calculated |
|---|---|
| **Net sales** (sales without VAT) | quantity x price / 1.05 |
| **Item cost** | quantity x the cost in force on the sale date. A refund does not take the cost back (my decision, 2026-12-24) |
| **Gross profit** (profit before rent, wages and bills) | net sales - item cost |
| **Margin** (share of net sales kept as gross profit) | gross profit / net sales x 100 |
| **Operating profit** (profit after running costs, from step 6) | gross profit - expenses - wages - wasted stock |

**Example.** One latte sells for AED 21.00 and costs AED 6.00 to make.
- Net sales: 21.00 / 1.05 = **20.00** (VAT is 1.00)
- Gross profit: 20.00 - 6.00 = **14.00**
- Margin: 14.00 / 20.00 = **70%**

The common mistake is taking 5% of 21.00, which gives 1.05. VAT is 5% of the price *before* VAT.

Figures are rounded only when shown on screen, so small rounding errors do not add up.
The VAT rate is a setting, because a very small business may not be registered for VAT.

## 7. Findings and recommendations (rules 1 and 2)

Each check is ordinary code with a fixed rule. The AI does not find problems.

| # | Check | Files needed | Step |
|---|---|---|---|
| 1 | Popular products that earn little profit | sales, costs | 5 |
| 2 | Profit falling over time | sales, costs | 5 |
| 3 | Item cost rising while the price stays the same | sales, costs | 5 |
| 4 | Spending per receipt falling while the number of receipts is steady (or rising, since step 9) | sales | 5 |
| 5 | Unusually weak days or hours | sales | 5 |
| 6 | Days with regularly higher expenses | expenses | 6 |
| 7 | More staff hours than the sales at that time need | shifts, sales | 6 |
| 8 | High waste, or stock that does not add up | inventory | 6 |
| 9 | Regular customers coming back less | customers, sales | 6 |

If a file is missing, the check says "Not checked: needs staff_shifts.csv". It never stays silent.

**Every finding shows the same parts:**

1. **What we saw:** the figures and dates
2. **Evidence:** a table and chart, and which files and how many rows they came from
3. **Money involved:** AED per month, with the formula shown
4. **How sure we are:** high, medium or low, from a fixed rule such as how many weeks the pattern lasted
5. **Possible reasons, not proven**
6. **What to check first**
7. **Suggested action**, with Approve and Reject buttons

**Ranking:** by money involved, with less certain findings lowered.

**Correlation and causation.** **Correlation** means two things move together. **Causation** means one makes the other happen. AURELIA's data can show the first, almost never the second. So:
- findings say "happened at the same time as", never "caused by"
- comparisons are like with like, for example Mondays with Mondays
- other explanations, such as Ramadan, holidays or summer, are listed

Exact arithmetic is different: "profit per latte fell because its cost rose by AED 2" follows from the formula, so the app may say it.

## 8. How each rule is kept

| Rule | How the app keeps it | How we prove it |
|---|---|---|
| 1 Supported by data | A finding without evidence cannot be shown | A test tries to create one and must fail |
| 2 Correlation, not causation | Fixed wording and a "not proven" label | Read every finding in step 9 |
| 3 Reliable maths | All figures come from one calculation file | Tests against a hand calculation |
| 4 Missing data first | Checks run before calculations | Tests with deliberately broken files |
| 5 Owner approves | Approve only writes to the log; the app has no way to change anything else | Test the button and check nothing else changed |

## 9. AI analyst (designed fully in step 7)

1. I ask a question.
2. The AI chooses from a fixed list of our own calculations, for example "profit by product for March".
3. Our code runs it and hands back the figures.
4. The AI writes the answer in plain words.
5. Code checks that every number in the answer appears in the figures it was given. If one does not, the answer is not shown.

If the data is missing, it says so and names the file it needs. It starts on Sonnet 5.6. Before it is switched on, I will be told the expected cost and will set a low spending limit myself.

**Privacy:** when it is on, the question and the figures it needs are sent to Anthropic. A real owner must agree first. When it is off, nothing leaves the laptop.

## 10. Two versions, one app

| | Public site | My laptop |
|---|---|---|
| Data | Fake café only | Fake café or uploaded files |
| Upload | Off | On |
| AI analyst | Recorded answers, labelled | Live, if switched on |
| Decisions | Forgotten when the visitor leaves | Saved in a file |

The app starts in public mode unless a private settings file on my laptop says otherwise. If I forget something, the safe version is what appears.
Uploaded files, decisions and the AI key are kept out of GitHub.

## 11. Project folders

```
app.py                 starts the app
screens/               one file for each screen
aurelia/
  load.py              reads the files
  checks.py            missing-data checks
  calculate.py         every financial figure
  findings.py          the nine checks and the ranking
  decisions.py         the approval log
  analyst.py           the AI analyst (step 7)
sample_data/           the fake café's CSV files
fake_data_maker/       makes the fake data, and holds ANSWERS.md
tests/                 checks that the code is right
docs/                  brief, plan, progress, learning notes
README.md              the project's front page on GitHub
requirements.txt       the list of libraries to install
```

## 12. Build order

| Step | We build | My decisions first | Finished when |
|---|---|---|---|
| 2 | Setup, all six fake files, upload for sales and item costs, missing-data checks | Café name, menu, prices, hours | Sample files load; a broken copy is flagged correctly |
| 3 | `calculate.py` | None expected | It matches my hand calculation on a tiny example |
| 4 | Overview screen | Chart style and layout | A test shows chart figures equal step 3 figures |
| 5 | Checks 1 to 5, ranking, approval log | What counts as low margin, how big a problem must be | Every finding shows its evidence |
| 6 | Upload for the other four files, checks 6 to 9 | Limits for the new checks | Each file loads and matches a small hand calculation |
| 7 | AI rules, before any chat screen | Spending limit | It refuses when data is missing |
| 8 | Chat screen, recorded answers | Which questions to record | Questions and answers work in the app |
| 9 | Final review, second messy fake business, 5-minute demo script, test with a newcomer | None expected | Rules pass; hits and misses are reported |
| 10 | Styling, README, publishing | The final look | The live site works with fake data only |

At the end of each step we save a version in Git and update `PROGRESS.md` and `LEARNING.md`.

## 13. Keeping the hidden-problem test honest

- The nine checks above were written **before** the fake data exists, so they are not shaped to fit it.
- At least one hidden problem will be of a kind **not** in that list. AURELIA may miss it, and that is a real result.
- Some harmless patterns will look like problems, to catch false alarms.
- **Nobody opens `fake_data_maker/` in steps 3 to 8.** It is opened in step 9 to mark the results.
- The second fake business is made in step 9, after the checks are finished. Its result is reported as it comes out, before any fixes. See `RESULTS.md`.

## 14. Not included

Logins, stored customer accounts, live links to tills or accounting software, forecasts, and automatic changes to a business. "Connects its datasets" means uploading CSV files for now.
