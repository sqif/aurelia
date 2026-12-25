# Results: what AURELIA found and what it missed

**All data here is fake.** Finding problems in invented data shows that the method works. It does not show that
AURELIA has saved anyone money.

## 1. What the app reported on the fake café

Recorded on 2026-12-25 with the code of commit `9725d4f`, **before the answer file was opened**. This part was
saved in Git on its own first, so the order can be checked. Data: 1 January to 30 November 2026.

| Place | Finding | AED a month | How sure |
|---|---|---|---|
| 1 | More staff on shift than sales need at some times (Monday to Friday from 14:00, longest on Tuesday, 14:00 to 19:00) | about 7,026 | high |
| 2 | Spanish Latte sells well but earns little (margin 35.6%) | about 5,262 | high |
| 3 | Tuesdays are unusually weak (35% below other working days) | about 4,595 | high |
| 4 | Thursdays cost more in daily expenses ("Urgent supply top-up") | about 2,832 | high |
| 5 | Butter Croissant costs more to make, price the same (AED 4.10 to 7.30, since 1 May 2026) | 2,630 | high |
| 6 | Gross profit is falling (5.1%, first 3 months against the latest 3) | about 4,961 | low |
| 7 | Butter Croissant sells well but earns little (margin 44.9%) | about 554 | high |

Checks that showed no finding:

| Check | What it said |
|---|---|
| 4 Spending per receipt falling while receipts are steady | "Checked, nothing found" |
| 8 High waste, or stock that does not add up | "Checked, nothing found (2 under AED 500 a month not shown)": coffee beans missing (about AED 481 a month) and milk thrown away (about AED 395 a month) |
| 9 Regular customers coming back less | "Checked, nothing found" |
