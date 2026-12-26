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
**What you should see:** net sales of AED 1,657,770.48, gross profit of AED 1,037,907.68 and a margin of 62.6%, then the same figures for each product and month.

**New words:** **gross profit** is net sales minus what the items cost to make, before rent and wages. **Margin** is gross profit as a share of net sales. A **function** is a named piece of code that takes something in and gives an answer back, such as `by_month`.

**1. A product's cost went up in March. How does your app handle older sales?**
Each cost has a start date. For every sale, the code uses the newest cost that had started by that day. Older sales keep the older cost, so a price rise from a supplier does not change last month's profit.

**2. How do you know the profit figures are right?**
Three ways. A small example worked out by hand matches the code on every row. The product, day and month figures each add up to the overall total. A second, slower method that goes through the sales one at a time gives the same answer.

**3. Why not average the margins of all the products to get the overall margin?**
Products sell in different amounts. If one product sells 1,000 at a 40% margin and another sells 10 at 80%, the average says 60%, but the café really keeps about 40%. So I add up all the profit first, then divide by all the net sales.

## Step 4: The Overview screen

**How to run it:** in the project folder, `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, open http://localhost:8501 and click **Overview**.
**What you should see:** the FAKE DATA label, a warning about 2 days with no sales, net sales of AED 1,657,770.48, gross profit of AED 1,037,907.68, a margin of 62.6%, and four charts that change with the filters.

**New words:** a **filter** keeps only the rows you ask for. A **hover label** is the small box that appears when the mouse is over a bar.

**1. How do you know the charts show the right numbers?**
The screen does no maths. It filters the sales rows and asks the same calculation code that was tested in step 3. A test reads the numbers inside each chart and checks they equal the calculation, with and without filters.

**2. Why show a dash instead of 0 when something cannot be calculated?**
Zero is a claim: "this made no profit". A dash says "I do not know", for example when a product has no cost. Showing 0 could make an owner drop a product that is doing well.

**3. Why did you use bar charts?**
Bars start at zero, so their lengths compare fairly. Products have long names, so their bars are horizontal. Days with no sales show as gaps instead of a line drawn across them.

## Step 5: Findings and decisions

**How to run it:** in the project folder, `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, open http://localhost:8501 and click **Findings**.
**What you should see:** five ranked problems. The first is "Spanish Latte sells well but earns little", about AED 5,262 a month. Open a card to see its evidence and the Approve and Reject buttons. **Decisions** lists what you chose.

**New words:** **evidence** is the figures, dates and file rows behind a finding. An **estimate** is a careful guess from the data, not an exact result. A **log** is a list that only grows: new lines are added and old ones stay.

**1. How do you stop the app from giving advice without evidence?**
A finding is built from seven required parts, and one of them is the evidence: a table, a chart, the files, the number of rows and the dates. If any part is missing, the code refuses to create the finding. A test tries to create one without evidence and checks that it fails.

**2. Profit fell in the same months as something else. Why not say one caused the other?**
Because sales data only shows that two things happened together (correlation). It cannot show that one made the other happen (causation). Ramadan, summer or roadworks could explain it. So the app says "happened at the same time as", labels its reasons "not proven", and says what to check first.

**3. How do you decide which problem comes first?**
By the gross profit involved each month, lowered when we are less sure: high counts fully, medium as 75% and low as 50%. For example, falling profit is about AED 4,961 a month but its certainty is low, so it ranks below a AED 2,630 problem that is certain. The rules were fixed before I saw the results, so they were not shaped to fit the sample.

## Step 6: The other four files

**How to run it:** in the project folder, `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, then open http://localhost:8501. Press Ctrl+C to stop.
**What you should see:** six files listed on **Your data**; an operating profit of AED 69,443.10 and a "Where the money went" chart on **Overview**; eight ranked problems on **Findings** (seven before step 9).

**New words:** **operating profit** is what is left after item costs, expenses, wages and wasted stock. A **rota** is the plan of who works when. A **gap** is a stretch of time where a file has no information.

**1. What is the difference between gross profit and operating profit?**
Gross profit is net sales minus what the items cost to make. Operating profit also takes off rent and other expenses, wages and wasted stock. The café makes about AED 1.04 million gross profit but only about AED 69,000 operating profit, so running costs matter a lot.

**2. What happens if one of the files is missing or has a gap?**
Operating profit is shown as a dash, and the screen names what is missing and for which dates. It is never counted as zero, because that would make the business look more profitable than it is.

**3. How does your app decide there are too many staff, and what can it not see?**
It works out how much the café usually sells for each staff hour. If an hour needs, say, 3 people for its sales but has 6, again and again, it is flagged. At least 2 people are always allowed. It cannot see preparing, cleaning or visitors who buy nothing, so it says what to check before changing the rota, and it never names a staff member.

## Step 7: The AI analyst's rules

**How to run it:** in the project folder, `.venv\Scripts\python show_analyst.py`. It is free: a stand-in plays the AI.
**What you should see:** three questions. June's profit is ANSWERED (operating profit AED 10,165.70) with its files and rows. December is REFUSED, because the data ends in November. The last one is BLOCKED, because the stand-in invented a figure.

**New words:** a **stand-in** is a pretend part used in tests, so they are free and always the same. An **API** is a way for one program to ask another for something. A **token** is a small piece of text, and AI is priced by tokens. An **API key** is a password for a program.

**1. How do you stop the AI from making up numbers?**
The AI never calculates. It picks from a fixed list, for example "total operating profit in June", and my code works out the figure. The AI then writes a sentence, and code checks that every number matches a figure we supplied and that the words around it fit. If anything is wrong, the answer is not shown.

**2. What happens if the data needed for an answer is missing?**
Code refuses, not the AI. For example, if the staff shifts file is missing, a question about operating profit gets no number and no zero. It says what is missing and which file is needed. Tests take each file away and check this.

**3. What can your check not catch?**
My first version had a list of banned words, and "Rent hurt profit" got through because nobody had banned "hurt". Now the AI may only use words from a short allowed list. Hints still get through, such as "With wages up 3.4%, net sales fell 19.7%". It also blocks some good answers. So the app always shows our own figures, dates and files next to the answer.

## Step 8: the chat screen

**Run it:** `.venv\Scripts\python -m streamlit run app.py`, then open **Ask AURELIA**. With the AI off you see five example questions on the fake café.

**New words:** a **rerun** is Streamlit running a screen's code again from the top, which it does after almost every click. **Session state** is the app's short memory between reruns. **Markdown** and **HTML** are ways of adding formatting to text with symbols or tags.

**1. Streamlit reruns the whole screen on every click. How do you avoid paying for the same question again?**
The question box gives the question only once, on the run where I press Enter. The answer is saved in session state, and reruns only show what is saved. If I type the same question again, I get the saved answer. Only a failed one is sent again.

**2. Were the example answers written by an AI?**
No. We wrote the words, and the screen says so. They go through the same code a real answer would, so the figures, the refusal and the check are real. One has a wrong figure on purpose, to show the check blocking it.

**3. Why are answers and product names shown as plain text?**
Names come from uploaded files. A file could hold something that the screen would turn into formatting or a link. Plain text shows exactly what is there and nothing more.

## Step 9: The final review

**How to run it:**
- `.venv\Scripts\python independent_check.py` works the café's figures out a second way.
- `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, then open **Findings**.

**What you should see:** the first command prints an operating profit of 69,443.10, the same as **Overview**. Findings shows eight ranked problems. Number 1 is "Customers spend less per visit". At the bottom, check 8 names coffee beans and milk as smaller problems.

**New words:** a **false alarm** is a problem that is reported but is not real. A **miss** is a real problem that is not reported. A **held-out test** is a test written before the code and first run after it, so the code cannot be shaped to pass it.

**1. How good is AURELIA at finding problems?**
On the fake café it found 5 of 11 hidden problems, found 1 partly and missed 5. On a second fake business it found 3 of 7, and its top finding was a false alarm. I improved it afterwards, but I do not count that as a score, because by then I had seen the answers.

**2. Why did you save the marks before fixing anything?**
If you see the answers and then change the rules, a good score proves nothing. It is like marking your own exam after reading the answer sheet. So the marks were saved in Git first, and later results are in their own section with a label.

**3. You allowed one more kind of problem. What did it cost?**
Check 4 now finds smaller receipts even when more people visit. That found a real problem in the café. In the flower shop it raised a false alarm: a cheap new posy brought more visitors, so the average receipt fell while total sales rose. Catching more problems often means more false alarms. The finding now shows total sales too, so the owner can judge.

## Step 10: Looks and publishing

**How to run it:** `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, then open **Findings**.

**What you should see:** warm cream and brown. The first problem has a thick brown border and says "Start here". Where the money went is drawn sideways, with each amount under its name. With no `local_settings.toml`, **Your data** says uploads are switched off.

**New words:** a **theme** is the app's set of colours and shapes, written in one file. **CSS** is the language that styles web pages. **Contrast** is how different the text colour is from the background. **Deploying** means putting the app on a server so others can open it. **Session** means one visitor's visit.

**1. How do you stop one visitor on the public site seeing another's decisions?**
The public copy writes no file. Each decision is kept in that visitor's session, which lives only while their page is open. I tested it with two separate browsers: one approved a finding with a note, the other saw nothing, and no file changed.

**2. Why is the public copy safe even if you forget a setting?**
The safe choice is the default. Uploads and the AI turn on only if a private file, `local_settings.toml`, says so. Git never takes that file, so the server does not have it.

**3. What did you change about the looks, and why?**
I kept the warm café colours and made the grey and yellow text darker so it is easier to read. The biggest problem has a box so a newcomer starts there. One chart series is striped, so colour is not the only difference. A large rise now reads "3.8 times as much" instead of "280% more".

## Any business (2026-12-26)

**New words:** a **local server** is a small program on your own computer that a web page can talk to. **Column matching** means working out that "Amount Paid" in one file and "Total" in another are the same thing.

**1. How can one app understand files from different businesses?**
It has a list of the things it needs, such as a date, a product and a price, and many names for each. It compares those with the file's column names, then checks that the values look right (a date column must hold dates). The owner sees the guess and can correct it.

**2. Why not let it guess the tax or the meaning of 03/04/2026?**
A wrong guess would change every figure and nobody would notice. So it asks.

**3. Why does a wholesaler get a different margin limit from a café?**
A café may keep 60% of each sale and a wholesaler 13%. One fixed limit would call every wholesale product a problem. The starting limit follows the business's own average, and the owner can change it.

## Easy files and a tech demo (2026-12-26)

**New words:** **optional** information can be left out, and the app still works. A **correlation** is when two things move together, such as visitors and sales.

**1. Website visitors and sales go up on the same days. Do visitors cause sales?**
Maybe, but this does not prove it. Both could rise because of something else, such as a holiday. So AURELIA says "moved together" and never "caused".

**2. Why take out what is usual for each weekday first?**
A shop may have more visitors and more sales every Saturday. That would look like a link even if the two had nothing to do with each other. Comparing a Saturday with other Saturdays is fairer.

**3. Why is a finding that is pure luck still possible?**
AURELIA compares many hours of many days. Throw enough coins and one will land heads ten times in a row. That is why each finding says what to check first.

**4. Why a made-up company and not Microsoft?**
Invented figures under a real company's name could be taken for real ones.

## Ask AURELIA in the new design (2026-12-27)

**New words:** a **template** is a sentence with gaps, such as "Net sales went from ... to ...". The code fills the gaps with figures.

**1. Is there AI in the Ask tab?**
No. We wrote the sentences and the code calculates the figures. An AI is only needed to understand a question that you type yourself.

**2. Why refuse a question instead of giving the best guess?**
An owner may act on the answer. "I do not know, because this file is missing" is safer than a wrong number that looks right.

**3. Why show a wrong answer on purpose?**
To prove that the check works. An AI can write a wrong figure that sounds sure of itself, so code compares every figure with our own before anything is shown.
