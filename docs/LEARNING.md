# Learning notes

Three interview questions for each step. Practise saying the answers in your own words.

## Step 1: The plan

**How to run it:** nothing to run yet. Read `PLAN.md`.
**What you should see:** a plan you could explain to a friend. If a part is unclear, ask before agreeing.

**1. Why does the AI not calculate the figures?**
An AI language model writes likely-sounding text, so it can state a wrong number confidently. In AURELIA, ordinary code does all the maths, and the same input always gives the same answer. The AI only explains those figures, and code checks that every number it writes came from them.

**2. A latte sells for AED 21.00 including 5% VAT. How much is VAT?**
AED 1.00. VAT is 5% of the price before VAT, so I divide by 1.05: 21.00 / 1.05 = 20.00, and the other 1.00 is VAT. Taking 5% of 21.00 gives 1.05, which is wrong. VAT is not the café's money, so counting it would make profit look too high.

**3. What is the difference between correlation and causation, and how does your app handle it?**
Correlation means two things move together. Causation means one makes the other happen. If sales fell in the same month a new barista started, that does not prove the barista caused it: it might have been Ramadan or summer. AURELIA says "happened at the same time as", lists other explanations and suggests what to check first.

## Step 2: Fake data and missing-data checks

**How to run it:** in the project folder, `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, then open http://localhost:8501. Press Ctrl+C to stop.
**What you should see:** a yellow FAKE DATA label, a warning about 2 days with no sales, 93,104 sales rows ready, and 100.0% of sales with a cost. Choose "My own files" and upload `broken_sales_example.csv` to see 4 rows set aside.

**New words:** a **virtual environment** (`.venv`) is a private folder of libraries for one project. A **library** is code someone else wrote that you reuse. A **commit** is one saved version in Git.

**1. What does your app do with a bad row in a file?**
It sets the row aside, shows its line number and the reason, and keeps going with the good rows. It never quietly fixes or guesses a value, because the owner would then trust a figure that is not in their data. If something essential is missing, such as a whole column, it stops.

**2. Why is a missing cost not treated as zero?**
A zero cost would make the product look like pure profit, and the owner might push the wrong item. Instead the app leaves those sales out of profit and says what share of sales the profit covers.

**3. How do you know your checks work?**
I wrote tests with pytest that break copies of the files on purpose: a bad date, a blank price, a repeated row, a missing column. Each test says what the app should report, so if a later change breaks a check, the test fails.

## Step 3: Profit and cost calculations

**How to run it:** in the project folder, `.venv\Scripts\python show_figures.py`.
**What you should see:** net sales of AED 1,657,770.48, gross profit of AED 1,038,200.68 and a margin of 62.6%, then the same figures for each product and month.

**New words:** **gross profit** is net sales minus what the items cost to make, before rent and wages. **Margin** is gross profit as a share of net sales. A **function** is a named piece of code that takes something in and gives an answer back, such as `by_month`.

**1. A product's cost went up in March. How does your app handle older sales?**
Each cost has a start date. For every sale, the code uses the newest cost that had started by that day. Older sales keep the older cost, so a price rise from a supplier does not change last month's profit.

**2. How do you know the profit figures are right?**
Three ways. A small example worked out by hand matches the code on every row. The product, day and month figures each add up to the overall total. A second, slower method that goes through the sales one at a time gives the same answer.

**3. Why not average the margins of all the products to get the overall margin?**
Products sell in different amounts. If one product sells 1,000 at a 40% margin and another sells 10 at 80%, the average says 60%, but the café really keeps about 40%. So I add up all the profit first, then divide by all the net sales.
