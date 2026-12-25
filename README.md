# AURELIA

A web app that looks through any small business's files and shows, with evidence, where money may be leaking.
A shop, a salon, a wholesaler or an online store can all use it: you drop in your files and it works out the rest.
It is a portfolio project by a future MIS (Management Information Systems) student.

**Live demo:** not published yet. _(The link will go here.)_

> **All the data here is FAKE.** Creekside Coffee, a café in Dubai, the flower shop and the hair salon in the
> pictures do not exist, and every figure about them is invented. It shows the method. It is not proof of real savings: AURELIA has never been used on a real
> business.

![An invented hair salon: each coin is about USD 100 of its sales](docs/images/salon-money.jpg)

## What it does

1. **Reads your files.** Only the sales file is needed. Item costs, bills, stock counts, members and staff shifts
   each show you more. They are CSV files (plain table files that Excel can save). AURELIA guesses what each file
   and column is, and you can correct it.
2. **Checks them first.** Missing or broken data is named before any result.
3. **Calculates with ordinary code.** Sales without VAT, item cost, gross profit, margin, and operating profit
   (what is left after rent, wages and waste).
4. **Runs nine fixed checks** and ranks the problems by money and by how sure it is. A check that your files cannot
   answer says so.
5. **Shows the evidence** for each one: a chart, a table, the files used, the formula, other explanations and
   what to check first.
6. **Leaves the decision to the owner.** Approve and Reject only write down the choice. Nothing in the business
   is changed.

![The evidence behind one finding](docs/images/salon-finding.jpg)

![Loading your own files](docs/images/own-files.jpg)

### Five rules it was built around

| Rule | How |
|---|---|
| Recommendations need real data | A finding without evidence cannot be created |
| "Happened together" is not "caused" | Reasons are always labelled "not proven" |
| Code does the maths, not an AI | An AI may only choose from a fixed list of calculations |
| Missing data comes first | Warnings stand above the results |
| The owner decides | Approving saves a line and does nothing else |

## Honest test results

Problems were hidden in the fake data, with the answers in a separate file the app never reads. The first
results were saved **before** the answers were opened and were never changed. Full story:
[docs/RESULTS.md](docs/RESULTS.md).

| Fair score (first run) | Found | Partly found | Missed |
|---|---|---|---|
| Fake café, 11 hidden problems | **5** | 1 | 5 |
| Fake flower shop, 7 hidden problems, messier files | **3** | 3 | 1 |

On the flower shop, the **number 1 finding was a false alarm**: it took the shop's weekly flower buying for an
extra cost.

**After seeing the answers**, two rules were changed and some bugs fixed. These are *not* test scores, because
the answers were already known:

- Café: 6 found, 3 partly, 2 missed. Regular customers slowly leaving, and discounts given after 20:00, are
  still missed.
- Flower shop: still 3 found, 3 partly, 1 missed. The first false alarm is gone, but a **new** one took first
  place, a side effect of one of the rule changes.

The flower shop is also a weaker test than real data: the same AI wrote the checks and that data.

## The AI analyst (switched off)

"Ask AURELIA" is meant to answer questions in words. It is only in the first version of the app, not in the new
design yet. **No real AI has been tried.** It is off, and the screen
shows example answers that **we wrote ourselves**, labelled that way. The rules around it (it refuses when data is
missing, and blocks numbers our code did not calculate) are built and tested with a stand-in.

![The Ask AURELIA screen with an example written by us](docs/images/ask.png)

## Limits

- Not tested: a real AI, real business data, and a real newcomer using the app.
- Other kinds of business were tried only with small invented files (a salon, a wholesaler and an online shop). There
  are no fair scores for those.
- Excel files must be saved as CSV first.
- Discounts kept in their own column are not taken off. AURELIA warns you when it sees one.
- In the new design, decisions are kept in the browser only.
- No check for discounts, for one product being returned more often, or for members leaving one by one.
- A season, such as summer or Ramadan, can hide a problem or invent one.
- For your own files, the limits are only starting points. For example, a product "earns too little" when its margin
  is about 10 points below your own average. You can change them on the screen.
- "AED a month" shows how big a problem may be. It is not money that will come back.
- When bad rows are set aside, the warning counts them but does not say how much money they hold.

## Who did what

The code and the tests were written with **Claude**, an AI coding assistant. I chose the problem, the business
rules, the looks and the tools, and decided what to do when the tests showed weak spots.

## Run it (Windows)

You need Python 3.13. Run these in PowerShell, inside the project folder.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

```powershell
.venv\Scripts\python start.py
```

Your browser opens by itself. After the first time, you can just double-click `Start AURELIA.bat`.

The app runs only on your own computer. Your files are read there, are not saved, and are not sent anywhere. The page
offers "Use my own files" only when that local program is running, so a copy on a website shows only the invented
businesses. There are two looks: cream (the normal one) and blue (add `/blue.html` to the address).

Other things to try:

```powershell
.venv\Scripts\python -m pytest
```

```powershell
.venv\Scripts\python independent_check.py
```

```powershell
.venv\Scripts\python show_analyst.py
```

The second one works out the café's figures again without the app's code. The third shows the AI rules at work,
for free.

## Where things are

| Folder or file | What is in it |
|---|---|
| `start.py`, `web/` | Starts the app, and its pages |
| `aurelia/` | Loading, checks, calculations, the nine checks, and the AI rules |
| `aurelia/match.py`, `report.py`, `server.py` | Understand any business's files, build the report, and pass it to the page |
| `app.py`, `screens/` | The first version of the app, made with Streamlit |
| `sample_data/`, `second_business/` | The two fake businesses |
| `fake_data_maker/` | Makes the fake data and holds the hidden answers. The app never reads it |
| `tests/` | Automatic tests |
| `docs/` | The brief, plan, progress, results and demo script |

## Licence

[MIT](LICENSE): you may use the code if you keep the licence text with it.
