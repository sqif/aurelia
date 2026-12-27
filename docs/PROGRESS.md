# Progress

**Now:** AURELIA works for any business, in the new design, on the branch `any-business`. **The website has not been published.** Fair scores stay **5 of 11** on the café and **3 of 7** on the flower shop. **No real AI has been tried yet.**
**Next:** move the decision log and Ask AURELIA into the new design. `PUBLISH.md` still describes Streamlit, which I turned down, so it must be rewritten before publishing.

**Only I can do:** run the newcomer test and practise the demo (`DEMO.md`), and try a real AI if I want to pay for it.

**Not done:** my own hand calculation. Claude worked the example out by hand instead, before running it. To check it myself, see the table at the top of `tests/test_hand_example.py`.

## Done
| Step | Result | Date |
|---|---|---|
| Interview | Decisions saved in `BRIEF.md`, Part 2 | 2026-12-23 |
| 1 Plan | `PLAN.md` written and agreed. Tools chosen: Streamlit, pandas, Plotly, pytest | 2026-12-23 |
| 2 Data and upload | All six fake files made. "Your data" screen loads sales and item costs and flags missing data. 33 tests pass | 2026-12-23 |
| 3 Calculations | `calculate.py` gives net sales, VAT, item cost, gross profit and margin. It matches a hand calculation done by Claude, not by me. 59 tests pass | 2026-12-24 |
| 4 Dashboard | Overview screen with key figures, four charts, date and product filters. Chart figures equal step 3 figures. 69 tests pass | 2026-12-25 |
| 5 Findings | Checks 1 to 5, ranked, each with its evidence. Findings and Decisions screens. Approve and Reject only write to the log. 120 tests pass | 2026-12-25 |
| 6 Other files | All six files load. Operating profit. Checks 6 to 9. 147 tests pass | 2026-12-25 |
| 7 AI rules | The analyst picks from a fixed list, code calculates and checks the answer, and it refuses when data is missing. Off by default. No chat screen, no paid call. 508 tests pass | 2026-12-25 |
| 8 Chat screen | "Ask AURELIA": five examples written by us while the AI is off, a question box when it is on. Tried with a stand-in only | 2026-12-25 |
| 9 Final review | Results marked in `RESULTS.md` before any change. Every figure matched by a second program. Flower shop made, uploaded and marked. Two rules changed, bugs fixed, demo script written. 606 tests pass | 2026-12-25 |
| 10 Looks and public copy | My choice: warm café, sharper (A), and the MIT licence. Public copy tested from a fresh copy with two separate browsers. README with screenshots. 618 tests pass. Not published | 2026-12-25 |
| 11 Any business | New design (no Streamlit) and "Use my own files" for any kind of business. 653 tests pass | 2026-12-26 |
| 12 Easy files and a tech demo | Simple file screen, Excel files, optional extra information, a Home button, an invented technology company as the main demo, and a third look. 670 tests pass | 2026-12-26 |
| 13 Ask AURELIA in the new design | An Ask tab with ready-made questions for the examples and for own files, answered by code. The paid AI stays off. 679 tests pass | 2026-12-27 |
| 14 Click everything | Every button pressed from every screen, plus random clicking, by a program using a real browser. Bugs found and fixed. 681 tests pass | 2026-12-27 |
| 15 Two examples | My decision: the app shows only the technology company and the café. The flower shop stays as a test. 680 tests pass | 2026-12-27 |
| 16 Phones | Its own layout for phones and small tablets, upright and on their side. Tested with finger taps and swipes at eight sizes in a browser, not yet on a real phone. Loading your own files still needs the laptop | 2026-12-27 |

## Click everything (step 14)
Bugs found and fixed:
- A typed bill with no name, the same bill typed twice, or a special day with no date was left out without a word. AURELIA now asks first.
- Decisions were kept apart for each look. They now belong to the business, and older ones are still read.
- "Back" always went to the list. It now goes back to where you came from: the list, your decisions or the question.
- Changing a tab in the panel, or approving, zoomed the picture out. It now stays as it was.
- Pressing a button with the keyboard lost your place. It is now kept, also on the files screen, where the bar at the bottom could cover what was chosen.
- Closing the file window, then dropping a file, could label the file wrongly.
- Two messages about broken files were unclear. They now say what is wrong and what to do.

## Ask AURELIA in the new design (step 13)
- My decision: bring it into the new design, with the paid AI off.
- `aurelia/questions.py` holds the questions. They go through the same rules as the AI version (`analyst.py`), but our own code plays the AI's part, so it costs nothing and nothing is sent.
- Claude's choices: five questions for any business, plus two for our examples only (a month with no data, and a wrong answer on purpose). A question that does not suit an owner's data is left out. The checks now work in any currency, not only AED.
- Not in the new design yet: typing your own question. It needs a paid AI, a spending limit I set, and my yes.
- My decision after seeing it: "What AURELIA checked" and the files and limits are small tabs at the top of the panel, not lists that open into a long scroll.
- My decision: inside a finding, the sections are tabs at the top too: Evidence, Money, How sure, Reasons and Action. The amount and the certainty are always in sight.
- My decision: no separate Home button. Clicking the name AURELIA goes back to the opening screen.
- My idea: the name AURELIA appears on the gold middle as you zoom in, and fades as you zoom out (mixed and blue looks; cream has no zoom).

## Easy files and a tech demo (step 12)
- My decisions: keep the general version and the opening, make adding files very easy, let owners add as much extra information as they like, a made-up technology company as the main demo (not Microsoft: invented figures under a real name could mislead), a way back to the opening, and a third look that mixes cream and blue.
- Claude's choices: the name Halvora, reading .xlsx with Python's own tools (no add-on), and the rule for "moves together with sales": at least 40 shared days, after taking out what is usual for the weekday and month, and a link of 0.35 or more.
- A file always wins over what was typed. The goal, the special days and the note change no figure.
- My decisions after seeing it: the mixed look opens first and cream is the second look, with a calmer navy instead of the bright blue. The two gaps in the demo company's data were removed. The café and the flower shop keep theirs.
- Each tab has its own arrangement of the same blades: every day (Money), petals for the days of the week (Problems), one fan for each leak (Inefficiencies), slices for products (Opportunities), a shell from first to last (Best products) and a dial (My decisions). I asked for this to be distinct but not wild.
- The picture is also a tool: zoom with scrolling, pinching or the buttons, click a part to open it, and point at a day to compare it with the average for that weekday. This is in the mixed and blue looks. Cream has its own flat pictures and no zoom.
- The demo misses the discounts and shows a normal quiet Sunday as a problem. Both are written in its answer file.

## Any business (step 11)
- My decisions: no Streamlit, a modern look, and useful for any business, not only cafés. The café-only design is kept, so I can switch back.
- `web/` is the page, `aurelia/server.py` is a small program on my computer that the page talks to, `aurelia/match.py` works out what each file and column is, and `aurelia/report.py` builds the report. No new tools were added.
- Starting limits for own files (Claude's choice, changeable on the screen): margin 10 points below the business's own average, waste 8%, at least 1 person working, and the smallest problem about 0.4% of monthly sales.
- Rule changes for own files: weak days and hours must stand out from normal ups and downs, a fall that could be luck gets a lower certainty, and "Sales are falling" is checked when there are no costs. The café's findings did not change.
- Tried with invented files only: a hair salon, a wholesaler, an online shop, a garage, a business with 700 products and a big loss, and one with three sales.

## The fake café (my choices)
- **Creekside Coffee**, Dubai. Open 07:00 to 22:00 every day.
- Prices in AED, VAT included: Espresso 12, Flat White 19, Latte 20, Spanish Latte 22, Iced Americano 17, Karak Chai 7, Fresh Orange Juice 20, Butter Croissant 14, Za'atar Manakish 15, Avocado Toast 32, Chicken Halloumi Sandwich 29, Date Cake 24.
- Data covers 1 January to 30 November 2026.

## What exists now
| File | What it does |
|---|---|
| `start.py`, `web/`, `aurelia/server.py`, `aurelia/match.py`, `aurelia/report.py` | The new app. See "Any business" above |
| `make_examples.py` | Writes the two example businesses for the page |
| `app.py`, `screens/your_data.py` | The first version (Streamlit) and its first screen |
| `screens/overview.py` | Key figures, charts and filters |
| `screens/findings.py`, `screens/decisions.py` | Ranked problems with Approve and Reject, and the log of decisions |
| `screens/ask.py` | The Ask AURELIA screen. No maths |
| `aurelia/examples.py` | The five example questions and the words we wrote for them |
| `screens/shared.py` | Chooses the data for a screen, and where decisions are kept |
| `aurelia/findings.py` | Checks 1 to 9, the rules and the ranking |
| `aurelia/decisions.py` | Adds lines to `decisions.csv` (laptop only, ignored by Git) |
| `aurelia/overview.py`, `aurelia/charts.py` | Filtering and formatting, and the Plotly charts. No maths |
| `aurelia/sample.py` | Loads the fake café and recognises copies of both fake businesses |
| `aurelia/load.py` | Reads a CSV and matches column names |
| `aurelia/checks.py` | Missing-data checks. one function per file (`CHECKS`) returns the clean table, rows set aside and messages |
| `aurelia/settings.py` | Uploads are off unless `local_settings.toml` says on. Also holds the VAT rate (5% unless changed) |
| `aurelia/calculate.py` | Every financial figure, including running costs and operating profit |
| `show_figures.py` | Prints the fake café's figures in the terminal |
| `aurelia/analyst.py` | The AI analyst's fixed list, refusals, evidence and what may be sent |
| `aurelia/answer_check.py` | The code check on every answer the AI writes |
| `aurelia/claude_api.py` | The connection to the real AI. Used only when switched on |
| `show_analyst.py` | Free demo: one answered, one refused and one blocked question |
| `aurelia/question_rules.py` | Refuses questions about the future, and answers for the wrong dates |
| `independent_check.py` | Works the café's figures out again without the app's code |
| `second_business/` | The fake flower shop's six messy files. Only for testing, not shown in the app |
| `docs/RESULTS.md`, `docs/DEMO.md` | The marks, and the demo script with the newcomer test |
| `tests/` | Includes `test_ask.py` for the chat screen |

**The chat screen (step 8)**
My choices (2026-12-25): one answer at a time with the question buttons on top, and five examples.

| Rule | How |
|---|---|
| AI off (the default, and always on the public site) | Examples on the fake café, labelled "written by us, not by an AI". No question box. Hidden when my own files are chosen |
| AI on | Needs `allow_uploads`, `ai_analyst` and a key in `local_settings.toml`. A question box appears after ticking the agreement |
| No paying twice | A question is sent once. Asking it again shows the saved answer. Only a failed one is sent again |
| New files | Old answers are not shown and the agreement is asked again |
| Real answers later | Paste the AI's two replies into `examples.py` and change `LABEL` |

Saved answers are forgotten when the browser page is reloaded. A long list of findings makes a long page.

**To add a check:** add it as a function in `findings.py`, add its name to `NAMES`, and add it to the list in `run_checks`. Put its AED formula in `calculate.py`. A check must return a `CheckResult`, and a `Finding` is refused unless all seven parts are there. `not_checked` needs a reason. Screens get data from `shared.choose_data`.

**For any screen:** get lines with `line_figures` once, then use `total`, `by_product`, `by_day` or `by_month`. Do no maths in the screens. The fake café always uses 5% VAT; use `settings.vat_percent()` only for the owner's own files. An empty figure (NaN) means "cannot be calculated": show it as a dash, never as 0. Always show "Before rent, wages and other expenses". The Overview reads the owner's files from `st.session_state["own"]` when `use_own` is set.

## Looks (my choices, steps 4 and 5)
- Warm café style: cream background, coffee-brown and caramel charts (set in `.streamlit/config.toml` and `aurelia/charts.py`).
- Overview is one scrolling page: filters, key figures, then charts.
- Findings: one short card per problem, details open on click, and a table of what was checked at the bottom.

## Rules set in step 5
My choices (2026-12-25): **low margin is below 50%**, and a problem must involve **at least AED 500 a month** to be shown. Smaller ones are named in one line since step 9.

Claude's choices, fixed in commit 5af7b98 **before** the checks were run on the fake café:

| Rule | Value | Why |
|---|---|---|
| "Now" | The latest 3 whole months | Old problems that are fixed should not be shown. Part months are left out |
| Popular (check 1) | At or above the middle product, by items or by net sales | Half the menu, whatever its size |
| Falling (checks 2, 4) | 5% or more, against the 3 months before, then against the first 3 months | Smaller changes are ordinary ups and downs. Two starting points catch sudden and slow falls |
| Steady receipts (check 4) | Moved less than 10% | A rise counts too since step 9 |
| Cost rise (check 3) | 5% or more, counting only the part a price rise did not cover | |
| Weak day (check 5) | 15% or more below similar days, in at least 65% of weeks | Monday to Friday are compared with each other, Saturday with Sunday |
| Weak hours (check 5) | 30% or more below the same hours on similar days | One hour jumps around more than a day |
| Average day | Every weekday counts the same. Days with no sales are left out, never 0 | A month with five Saturdays is not "better" |

**How sure we are**
- Check 1: below the limit for 3 or more months in a row is high, 2 is medium, 1 is low. One level lower if under 95% of its sales have a cost.
- Checks 2 and 4: every recent month below every earlier month, **and** lower than the same months last year, is high. Without last year's data the most it can be is medium, because it could be the season.
- Check 3: higher for 8 weeks or more is high, 4 is medium, less is low.
- Check 5: weak in 80% of at least 8 weeks is high, otherwise medium. Fewer than 8 weeks is low.

**Ranking:** AED per month x 1 (high), x 0.75 (medium) or x 0.5 (low). Everything is in gross profit, so findings compare fairly. Without a cost file, checks 4 and 5 use net sales and say so.

**Changes made after seeing the results on the fake café**
- No rule or limit was changed.
- One bug was fixed: a cost already in force for all 3 recent months was labelled an estimate, because the first sale of the day is after midnight.
- Dates were added to two sentences, and a note about the blind spot below.

**Known blind spot, for step 9:** check 4 reports a fall in spending per receipt only while the number of receipts moves less than 10%. On the fake café it reports nothing, although spending per receipt from September to November is 10.4% below the 3 months just before (past the 5% limit) and 10.9% below the first 3 months. Receipts rose 19.5% and 10.6% in those two comparisons, so both were rejected. (An earlier version of this note blamed the 3-month averaging. That was wrong: corrected in step 6, with the figures calculated again.) This was noticed in the results, not in the answer folder. The rule was **not** changed, because that would be fitting the check to the sample. Decide in step 9, after the results are marked. Checks 2 and 4 also compare 3-month averages, so a drop that began in the last month or two can be missed.

## Rules set in step 7
My choices (2026-12-25): a limit of **$5 a month** with auto-reload off, Anthropic's own library as an **optional extra** (`requirements-ai.txt`), and **no live trial yet**.

Claude's choices:

| Rule | Value |
|---|---|
| The fixed list | total, by product, by month, compare, findings, missing data. 11 measures, from net sales to operating profit |
| What is sent | The question, the dates, product names, calculated figures and what the findings saw. Never rows, or receipt, customer or staff ids |
| Refused by code | No sales file, dates outside the data, missing costs, a gap in running costs, a check that did not run, splitting wages or rent by product, a question naming a receipt, customer or staff id, anything not on the list |
| Limits | 3 calculations and 150 figures a question, 300 products, 500 characters a question, 4,000 tokens a reply |
| Rounding allowed | To whole AED. Further only with a word such as "about" |
| Strange product names | Too long, or with AED, % or a long number: sent as "Product 3" instead |
| Blocked answers | Not shown and not tried again. Our own figures are shown instead |

**How an answer is checked** (made stricter after the first version let through "Rent hurt profit" and a profit called a loss):
1. Findings must be quoted word for word. Our code wrote them, so the AI only picks which to quote.
2. Every other sentence needs a supplied figure, with its measure, product and dates. So "Yes" and "No" are not allowed: code cannot tell if they are true.
3. Only words on a short list may be used (`WORDS` in `answer_check.py`). A list of allowed words is safer than a list of banned ones, because nobody can think of every bad word.
4. The words next to a figure must fit it: profit or loss, up or down, highest or lowest.

**What the answer check cannot catch**
- A hint made only of allowed words: "With wages up 3.4%, net sales fell 19.7%."
- A change put in the wrong one of its two months: "fell by 19.7% in June", when it fell in July.
- Swapped figures in a sentence that names more months, products or measures than it has figures.
- A question the AI misunderstood, or a true answer that leaves out something important.

That is why our figures, dates and files are always shown beside the answer, and every answer starts with "Dates used:".

**The price: some good answers are blocked.** Claude wrote 30 bad and 30 good answers before the fix, and ran them only after it. First run: 0 of 30 bad ones shown, 10 of 30 good ones blocked. After the last changes: 0 and 11. Of those 11, 6 are reworded findings and 5 use words such as "made" or "came". The real AI is told the rules and the list, so its share may differ. Only a live trial can show it.

**Dates in the question.** Code refuses years, quarters, months and dates outside the data, however they are written (2025, Q1 2025, 12/2025, FY25, last year). For "last Christmas", "Ramadan" or "last month", code refuses if the AI just uses all dates. **Limits:** if the AI picks wrong dates for such a phrase, code cannot tell, so look at "Dates used:". Years in words ("twenty twenty-five") are not recognised.

**The question itself is sent as typed**, so do not type a person's name in it. Known ids are refused, but names are not in the files, so code cannot spot them.

**Cost (estimated, not measured):** Sonnet 5.6 costs $2 per million tokens sent and $10 per million written (checked 2026-12-25).
- Usual question: 2,900 sent and 800 to 2,300 written = $0.0058 + $0.008 to $0.023 = **about 1.4 to 2.9 US cents**.
- Trial of 20 questions: **about $0.28 to $0.58**. The worst case our limits allow is about 13 cents a question.

**To try the real AI later (I do these steps myself):**
1. Anthropic's terms for individuals say the account holder must be 18 or older. If I am not, an adult has to own the account and decide.
2. On platform.claude.com, buy $5 of credit and leave auto-reload off. Set the monthly limit to $5 at `platform.claude.com/spending/spend-limits`.
3. Run `.venv\Scripts\python -m pip install -r requirements-ai.txt`.
4. Make a key at `platform.claude.com/keys/api-keys`. In `local_settings.toml` (ignored by Git, and it needs `allow_uploads = true`) add `ai_analyst = true` and `anthropic_key = "..."`. Never paste the key into a chat.

## Rules set in step 9
All made after the hidden answers were opened. The first scores in `RESULTS.md` never change.

My choices (2026-12-25):
- **Check 4** reports smaller receipts when visits are steady **or rising**. Known price: a cheap new product that brings more visitors looks like a problem. I saw this false alarm on the flower shop and chose to keep the rule.
- **Check 9** stays as it is, so it still misses regulars who leave one by one while new ones join.
- **AED 500** stays the line for a card. Smaller problems are named in one line in "What AURELIA checked".
- The second fake business is a flower shop. On 2026-12-27 I took it out of the app: only the technology company and the café are shown.

Claude's choices:
- **Questions about the future** ("How will we do next month?", "What if I raise prices?") are refused in code before anything is sent (`question_rules.py`).
- **Dates must match.** If a question names dates and the AI picks others, there is no answer. Month by month tables may show extra months. 12 test questions (24 tests) were written before the code and all passed on their first run.
- A thousands comma (2,400.00) is read as a number, unless the same column also uses commas for decimals (10,50).
- Product codes in small letters are read as capitals.
- Expenses called "purchases", "wholesale" or "cost of goods" are set aside with a warning, because item cost has them already. Equipment purchases are kept.
- A weekday that never has sales is called a weekly closing day, and other closed days are listed apart.

## Rules set in step 6 (fixed before checks 6 to 9 were run on the fake café)
My choices (2026-12-25):
- **Check 6:** a weekday is flagged when its daily expenses are **25% or more** above similar days.
- **Check 7:** the café needs at least **2 people** at any time.
- **Check 8:** more than **8%** of a stock item thrown away is too much.
- **Check 9:** a **regular** is a member with **2 or more visits in a month**. Flag a **10%** drop in their visits.
- "Urgent supply top-up" **is counted** as an expense, with a warning that it may overlap with item cost.

Claude's choices:

| Rule | Value |
|---|---|
| Check 6 | Only expenses marked `day`. Monday to Friday compared with each other, Saturday with Sunday, latest 3 whole months. Higher in at least 65% of weeks. AED = the gap x how often that weekday comes in a month |
| Check 7 | For each weekday and hour: people needed = sales / the café's usual sales per staff hour, rounded up, never below 2. Extra = 1 or more whole people above that, for 2 hours or more in a row, in at least 65% of weeks. All such times make **one** finding. No staff ID is ever shown |
| Check 8, waste | Wasted / (used + wasted) over the latest 3 months. AED = only the waste above 8% |
| Check 8, adding up | A day is wrong when opening + received - used - wasted differs from closing by more than 0.01. AED = the value of the missing stock |
| Check 9 | Visits by regulars a month, per day with sales. Compared like checks 2 and 4: with the 3 months before, then the first 3 |
| All checks | Still shown only from AED 500 a month, ranked the same way |

**How sure:** checks 6 and 7: under 8 weeks is low; true in 80% of weeks is high, otherwise medium. Waste: above 8% for 3 months in a row is high, 2 medium, 1 low. Adding up: 8 or more wrong days is high, 3 or more medium, else low. Check 9: like checks 2 and 4.

**Files and operating profit**
- Operating profit = gross profit - expenses - wages - wasted stock. Monthly bills are shared evenly over the days of their month.
- It is left empty, never 0, for a time with a gap: no file; a month with no expenses or without a monthly bill that other months have; a day with sales but no shift; more than 7 days in a row with no stock count; a bad row set aside (all months, if its date cannot be read); sales with no item cost.
- Expense rows for wages or ingredients are set aside, because they are counted elsewhere.
- A shift that ends before it starts ends the next day. Impossible: a time such as 25:00, start equal to end, longer than 16 hours, or one person on two shifts at once.

## Results on the fake café in step 6 (rules unchanged after seeing them)
| Figure (1 Jan to 30 Nov 2026) | AED |
|---|---|
| Gross profit | 1,037,907.68 |
| Expenses | 393,308.19 |
| Wages | 566,096.00 |
| Wasted stock | 9,060.39 |
| **Operating profit** | **69,443.10** |

- New findings: too many staff at some afternoon times (about AED 7,026 a month) and Thursdays' daily expenses (about AED 2,832 a month).
- Check 8 shows nothing: coffee beans missing (about AED 481 a month, 68 days since June) and milk thrown away (AED 395) are both under the AED 500 line.
- Check 9 shows nothing. **Possible blind spot, for step 9:** the number of members grew from 71 to 468 a month, so this check cannot tell whether each member comes less often.
- The tests took long partly because one test helper walked all 14,000 files in `.venv`. Fixed. The rest was the laptop being very busy and nearly out of memory. The app's screens never did that walk.

## Rules set in step 3
- A refund takes back the sale but not the item's cost, because a refunded coffee was still made and usually cannot be sold again (my decision, 2026-12-24).
- Margin uses only sales that have a cost, and is empty when those net sales are zero or less.
- "Profit covers" ignores the minus sign on refunds, so it stays between 0% and 100%.

## Rules set in step 2 (change any you disagree with)
- A sales row that is exactly repeated is counted once; the extra copy is set aside.
- A cost of zero or less is set aside, not used.
- Two different costs for one product on one date: both are set aside.
- Dates in the future are set aside.

## Looks and publishing (step 10)
- My choices (2026-12-25): style **A** (warm café, stronger contrast) and the **MIT** licence.
- Claude's choices: a "Start here" box on the biggest problem, a link to Findings on **Your data**, striped operating profit, "Where the money went" drawn sideways, and "Deploy" hidden.
- A rise of 100% or more is written as "3.8 times as much". No figure, rule or ranking changed.
- The date question now has a warning at the top of **Your data** and next to the question, and its file's box opens.
- My choices when publishing: public repository `sqif/aurelia`, and the name `sqif` with GitHub's private no-reply address. Older commits keep the placeholder name.

## Rules for every session
- Do not open `fake_data_maker/` in steps 3 to 8. It is for step 9.
- Ask me about looks, business rules, the fake café and technical tools. Decide the rest and tell me.
- If Sonnet fails to fix the same bug twice, tell me to switch to Opus 5.6 on High.
- End each step by updating this file and `LEARNING.md`.
