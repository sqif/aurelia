# AURELIA

A web app that looks through any small business's files and shows, with evidence, where money may be leaking.
A shop, a salon, a wholesaler or an online store can all use it: you drop in your files and it works out the rest.
It is a portfolio project by a future MIS (Management Information Systems) student.

**Live demo:** not published yet. _(The link will go here.)_

> **All the data here is FAKE.** The app has two examples, Halvora (a technology company) and Creekside Coffee (a café).
> They do not exist, and every figure about them is invented. It shows the method. It is not proof of real savings: AURELIA has never been used on a real
> business.

![The opening screen](docs/images/opening.jpg)

![An invented technology company: each blade is one day of its sales](docs/images/tech-money.jpg)

## What it does

1. **Reads your files.** Only the sales file is needed. Item costs, bills, stock counts, members and staff shifts
   each show you more. Excel (.xlsx) and CSV files both work. AURELIA guesses what each file and column is, and you
   can correct it. No file for your costs or bills? Type them in.
   You can also add closed days, special days, a sales goal, a note, and anything else you count each day, such as
   visitors. AURELIA shows whether that moves together with sales, and never says that one causes the other.
2. **Checks them first.** Missing or broken data is named before any result.
3. **Calculates with ordinary code.** Sales without VAT, item cost, gross profit, margin, and operating profit
   (what is left after rent, wages and waste).
4. **Runs nine fixed checks** and ranks the problems by money and by how sure it is. A check that your files cannot
   answer says so.
5. **Lets you explore the picture.** Each tab has its own shape. Zoom in, point at a day to compare it with a usual one,
   or click a part to open it.
6. **Answers ready-made questions**, such as "Did we make a profit in November?" or "Which problem should I look at first?".
   The picture shows the days, the product or the problem the answer is about.
7. **Shows the evidence** for each finding: a chart, a table, the files used, the formula, other explanations and
   what to check first.
8. **Leaves the decision to the owner.** Approve and Reject only write down the choice. Nothing in the business
   is changed.

![Each tab has its own shape](docs/images/six-tabs.jpg)

![The evidence behind one finding](docs/images/tech-finding.jpg)

![Loading your own files](docs/images/own-files.jpg)

![On a phone, upright and on its side](docs/images/phone.jpg)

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

The flower shop is not in the app, only in the tests. It is also a weaker test than real data: the same AI wrote the checks and that data.

## The AI analyst (switched off)

The **Ask** tab has ready-made questions for the examples and for your own files. No AI answers them: **we wrote the
sentences**, and AURELIA's code fills in the figures. Nothing is sent anywhere. The examples also show AURELIA refusing
a question about a month with no data, and stopping an answer with a wrong figure we put in on purpose.

Typing your own question needs a real AI. That is built only in the first version of the app, it is off, and **no real
AI has been tried**. The rules around it (it refuses when data is missing, and blocks numbers our code did not
calculate) are tested with a stand-in.

![The Ask tab, with an answer and the days it is about](docs/images/ask-new.jpg)

## Limits

- Not tested: a real AI, real business data, and a real newcomer using the app.
- Other kinds of business were tried only with small invented files (a salon, a wholesaler and an online shop). There
  are no fair scores for those.
- Old Excel files (.xls) and files with a password must be saved as .xlsx or CSV first.
- The technology company is a demo, not a test: it was written by an AI that knew the checks. One of its hidden problems
  is missed, and one finding is a normal quiet day (Sunday) shown as a problem (`fake_data_maker/ANSWERS_TECH_COMPANY.md`).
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
businesses. There are two looks: mixed (the normal one, with a blue engine and sound) and cream. A link under the money
overview takes you to the other one. The older all-blue look is still at `/blue.html`.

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
| `aurelia/excel.py`, `extras.py` | Read Excel files, and use the optional information |
| `tech_company/`, `sample_data/`, `second_business/` | The fake businesses. `second_business/` is a flower shop used only for testing, not shown in the app |
| `fake_data_maker/` | Makes the fake data and holds the hidden answers. The app never reads it |
| `tests/` | Automatic tests |
| `docs/` | The brief, plan, progress, results and demo script |

## Licence

[MIT](LICENSE): you may use the code if you keep the licence text with it.
