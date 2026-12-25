# Demo script (5 minutes)

**Before you start:** run `.venv\Scripts\python -m streamlit run app.py --server.address localhost`, open
http://localhost:8501 and click every screen once. The first load can take a minute. Choose **Fake café sample**.

| Time | Click | Say |
|---|---|---|
| 0:00 | **Your data** | "AURELIA looks at a small business's files and shows where money may be leaking. This café is fake. It was made up, with problems hidden inside, so the app could be tested." |
| 0:30 | Point at the table, then open **inventory.csv** | "It checks for missing data first. Here it says 68 stock rows do not add up. It never fills a gap by guessing." |
| 1:00 | **Overview** | "Net sales are AED 1.66 million, and gross profit is 1.04 million. That sounds great. After rent, wages and waste, only about AED 69,000 is left." |
| 1:45 | **Findings**, the box that says "Start here" | "These are ranked by money and by how sure the app is. Number 1: customers spend less per visit, about AED 10,600 a month, medium certainty." |
| 2:15 | Open **Evidence, reasons and what to check** on number 1 | "Here are the chart, the files and the formula. It says 'possible reasons, not proven', because the data shows what happened together, not why." |
| 3:00 | Type a short note, click **Approve**, open **Decisions** | "The owner decides. Approve only saves my decision. It changes nothing in the business." |
| 3:30 | **Ask AURELIA**, then the question about December | "There is no December data, so it refuses instead of guessing." |
| 4:00 | The question "How good was June 2026?" | "Here we put in a wrong number on purpose. The code catches it and blocks the answer. We wrote these examples; no AI did." |
| 4:30 | Stay there | "I tested it honestly. It found 5 of 11 hidden problems at first. I saved that score before I improved anything." |

Clicking Approve on your laptop adds a line to `decisions.csv`. To start clean, delete that file after practising.

## Hard questions, honest answers

**Did you write this yourself?**
"No, not the code. I worked with an AI coding assistant, Claude, which wrote the code and the tests. I chose the problem,
the business rules, the looks and the tools, and I decided what to do when the tests showed weak spots. I can explain how
it works and what it misses."

**What did it miss?**
"At first, 5 of 11 problems. After I saw the answers I changed two rules, so I do not count the better result as a score.
It still misses 75 regular customers who slowly left and a 25% evening discount. On a second fake business, a flower
shop, its number 1 finding was a false alarm."

**Would it save a business AED 10,000 a month?**
"I cannot say that. The amount is an estimate of how big the problem is, not money that will come back. A fix may not work
or may cost something, and two findings can be about the same money. It has never been used by a real business."

**Total sales went up. Why is number 1 a problem?**
"Maybe it is not. More people came, but each spent less. The app shows both figures and lists other explanations. That is
why it says 'medium' and why the owner decides."

**Why should I trust the numbers?**
"A second program works out the same figures in a different way, and they match to the last fils. That proves the maths,
not that the advice is right."

**Is the AI real?**
"The rules around it are built and tested with a pretend AI. No real AI has been tried yet, and it is switched off."

## Newcomer test (you must run this one)

Find someone who has never seen AURELIA. Open **Findings** on the fake café, say only "this is a tool for a café owner",
and do not help. Then ask:

1. "What is the biggest problem here, about how much money is it, and how sure is the app?"
2. "What would you check before doing anything?"
3. "If the owner fixes it, will they get that money?"

**It is a pass if, within 3 minutes and without help, they say all of these:**

1. Customers spend less per visit, about AED 10,600 a month, medium.
2. Any point listed under "What to check first" or "Other explanations".
3. "Not for sure" or "it is an estimate". A plain "yes" is a fail, even if the rest is right.

Write down their exact words and where they got stuck. Try two or three people if you can.

| Date | Who (no names) | 1 | 2 | 3 | Where they got stuck |
|---|---|---|---|---|---|
| Not done yet | | | | | |
