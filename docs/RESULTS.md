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

## 2. The marks

Marked on 2026-12-25 against `fake_data_maker/ANSWERS.md`, before changing any rule or code. **These marks are
final.** If a rule changes later, the new result goes in its own section and this table stays as it is.

### Score: 5 of 11 hidden problems found, 1 partly found, 5 missed

"Missed" means the owner would not learn about it from the Findings screen. A calculation behind the scenes does
not count.

| Hidden problem | Mark | Why |
|---|---|---|
| H3 Customers add food less often from September, so receipts shrink | **Missed** | Spending per receipt fell from AED 31.90 (April to June) to 27.26 (October and November), 15% less. Check 4 reports this only while receipts are steady, and it compared autumn with quiet summer and with Ramadan. Receipts were about 175 a day in both spring and autumn, but it never compared those two |
| H8 Milk thrown away jumps from about 2% to about 18% from 1 August | **Missed** | The app worked it out (AED 395 a month) but hid it, because it is under the AED 500 line. The owner sees only "2 under AED 500 a month not shown", without the word milk |
| H9 Coffee beans go missing from June | **Missed** | The same: AED 481 a month, AED 19 under the line. A warning does say that 68 stock rows do not add up, but not which item, when or how much |
| H10 75 loyal customers slowly stop coming from September | **Missed** | Their visits fell from about 845 a month (April to June) to 107 in November. Check 9 adds all regulars together, and other members came more often, so the total hid it |
| H11 From July, about 45% of receipts after 20:00 are charged 25% less than the menu price | **Missed** | None of the nine checks looks at prices charged. It gives away about AED 770 to 940 of net sales a month. The plan expected this could be missed |
| H4 Profit is lower in October and November than in April to June | **Partly found** | Right problem, wrong size and dates. The app said "Gross profit is falling", 5.1%, about AED 4,961 a month, low certainty, by comparing January to March with September to November. The planted fall is 17% (AED 3,505 to 2,894 on an average day). January to March contains Ramadan, which made "before" look low, and September was still good |
| H1 Spanish Latte sells most but earns little | Found | Margin 35.6% (planted: about 36%) |
| H2 Croissant cost rose twice, price did not | Found | From AED 4.10 to 7.30, since 1 May. The sentence gives the first and latest cost, not the step to 5.60 in between |
| H5 Tuesdays are much weaker | Found | 35% below other working days (planted: 35%), 13 of 13 weeks |
| H6 A regular extra cost on Thursdays | Found | "Urgent supply top-up", about AED 650 each Thursday (planted: about 640) |
| H7 Too many staff on Monday to Thursday afternoons, from 23 March | Found | Right days and hours, except Wednesday 18:00 to 19:00. Those four days come to AED 6,420 a month (the planted extra shifts cost about 6,605). It does not say when it began |

### Reported, but not planted

| Reported | Judgement |
|---|---|
| Butter Croissant sells well but earns little (AED 554 a month) | **Real, but not new.** It follows from H2: the higher cost pushed the margin under 50%. It is part of the same money as finding 5, and the screen says not to add findings up |
| Friday 14:00 to 16:00, one line inside the staffing finding (AED 606 of the 7,026) | **Mostly a false alarm.** Eight people really are on shift from 14:00 to 15:00, but that is the handover between morning and evening shifts, and Friday was planned as a justified busy day. The finding does say that overlap and other work are possible explanations |

### Harmless look-alikes: 12 planted, none reported as its own problem

Ramadan, summer, bills on the 1st, one-off repairs, summer electricity, slow-selling orange juice, normal croissant
waste, the November sign-up offer, one catering order, closed days and refunds were all correctly left alone. Two
notes: busy-day staffing was touched by the Friday line above, and Ramadan distorted the size of the profit fall (H4).

### What this says about AURELIA

- What it shows is trustworthy here: 6 of the 7 findings are planted problems and the seventh follows from one.
- **It misses a lot.** Five of eleven is a real weakness, and an owner should not read "nothing found" as "nothing
  wrong".
- Two misses are blind spots that the screen itself mentions under "What these checks cannot see" (H3 and H10).
  Two are hidden by the AED 500 line (H8 and H9). One has no check at all (H11).

## 3. The second business: Marigold Lane, a flower shop (also fake)

First run, 2026-12-25, with the app's code unchanged since `9725d4f`. The data and its answers were saved in Git
(`8f0cf13`) before AURELIA saw them. All six files went in through the real upload screen, with 31 columns matched by
hand. The member list was left out at first, then added. **These marks are final too.**

**This is a weaker test than real data.** The same AI wrote the checks and this data, and it had read the checks first.

### Score: 3 of 7 problems found, 3 partly found, 1 missed, and the top finding was a false alarm

| Problem | Mark | Why |
|---|---|---|
| F5 Potted Orchids are brought back far more often since August (1% before, 14% now) | **Missed** | No check looks at refunds for each product |
| F4 Wednesdays from 16:00 to 20:00 are weak | Partly found | "Wednesdays are unusually weak" (27%), about the right money, but it never says that only four hours are weak |
| F6 An extra assistant on quiet mornings, Sunday to Tuesday, 10:00 to 15:00 | Partly found | It named Monday 12:00 to 14:00 and Tuesday 13:00 to 15:00: AED 539 of about 1,170 a month. It missed Sunday, and put a Thursday handover first |
| F7 Members come back less from the middle of August | Partly found | Reported with low certainty and the wrong size (18%). It compared autumn with quiet summer. Against last autumn the fall is about 37% |
| F1 Single Red Rose sells most but earns little | Found | Margin 27.5% (planted: 27.5%) |
| F2 Rose Bouquet cost rose twice, the price only a little | Found | AED 46 to 66, price 114.29 to 120.00 without VAT |
| F3 Many lilies are thrown away | Found | 32.1% (planted: 32.5%), above the limit since June |

### Reported, but not a problem

| Reported | Judgement |
|---|---|
| **Number 1: "Mondays cost more in daily expenses", AED 28,734 a month, high certainty** | **False alarm, and a serious one.** Monday is when the shop buys its flowers. The same flowers are already in item cost, so they would also be counted twice in operating profit, without a warning |
| Staffing on Thursday 14:00 to 16:00 | False alarm: a shift handover |
| Staffing on Wednesday 16:00 to 18:00 | Real, but it follows from the weak Wednesdays (F4) |
| Rose Bouquet sells well but earns little | Real, but it follows from F2 |

Left alone, as it should: smaller receipts because of the new Mini Posy, Valentine's Day and Mother's Day, summer,
Fridays, normal flower waste, Chocolate Box, two typing mistakes in the stock book, and the yearly licence.
Some of these were only quiet because they are under AED 500: normal waste of roses, tulips and eucalyptus is above
the 8% limit, which was chosen for a café.

### How it coped with the mess

| Handled well | Handled badly |
|---|---|
| Every bad row was set aside and counted exactly: 21 blank, 25 impossible dates, 4 future dates, 11 quantities in words, 41 repeats | **29 large orders written as "2,400.00" were set aside.** Net sales showed AED 922,498 instead of about 1,001,855. The warning counts the rows but does not say how much money is left out |
| It asked whether the day or the month comes first | 128 codes in small letters (fl03) became 12 extra products with no cost. It did warn |
| Salaries were not counted twice | "Flower purchases" were not noticed as item cost |
| Missing rent, missing rota, missing stock counts and the product with no cost were all named, and operating profit stayed empty | The 3 days with a broken till were hidden in "and 58 more" closed Fridays |
| "Not checked: needs customers.csv", then the check ran when the file came | The screens did not say FAKE DATA for this shop |

The three totals it did show (net sales, item cost, gross profit) match a separate calculation to the last fils.

## 4. After the changes: MADE AFTER SEEING THE ANSWERS

**These are not test scores.** The rules below were changed on 2026-12-25 with the answers open, so of course they do
better on the same data. The fair scores are still **5 of 11** (café) and **3 of 7** (flower shop).

What changed:

| Change | Who decided |
|---|---|
| Check 4 now reports smaller receipts when visits are steady **or rising** (before: only steady) | Owner |
| Problems under AED 500 a month are named in the "What AURELIA checked" table. They still get no card | Owner |
| Check 9 (regular customers) stays as it was, so H10 is still missed | Owner |
| "2,400.00" is read as 2400, and fl03 as FL03. A note says so | Bug fix |
| "Flower purchases" are not counted as an expense, because item cost already has them. A warning says so | Bug fix |
| A weekly closing day and unusual closed days are listed apart | Bug fix |
| The flower shop is labelled FAKE DATA too | Bug fix |

### Café, after: 6 found, 3 partly, 2 missed

| Problem | Before | After |
|---|---|---|
| H3 Smaller receipts | Missed | Found, and now number 1: 10.4% less, about AED 10,648 a month. The true fall is about 15%, because September was still good |
| H8 Milk thrown away | Missed | Partly: named with AED 395, but with no dates or evidence |
| H9 Coffee beans missing | Missed | Partly: named with AED 481, but with no dates or evidence |
| H4 Lower profit | Partly | Partly, no change |
| H10 Regulars leaving, H11 discounts after 20:00 | Missed | **Still missed** |

### Flower shop, after: still 3 found, 3 partly, 1 missed, and still a false alarm on top

- Fixed: the false "Mondays cost more" (AED 28,734) is gone. Net sales, item cost and gross profit are now AED 997,926.67,
  439,877.60 and 520,596.69, the same as a separate calculation.
- **New false alarm at number 1:** "Customers spend less per visit", about AED 11,124 a month, high certainty. The shop
  began selling a small AED 15 posy, which brought **more** visitors. Total sales rose from AED 1,991 to 2,621 a day.
  This is the price of the check 4 change. The finding now shows total sales as well, so the owner can see it.
- New, and mostly a false alarm: "Mondays are unusually weak" (AED 1,217). Large wedding orders fell on other days.

## 5. Are the figures and the five rules right?

**Figures.** `independent_check.py` works the café out again without using AURELIA's code. All 10 main figures, the money
in all 8 findings and the 2 small stock amounts match to the fils. `tests/test_independent.py` checks this every time.

| Rule | Holds? | How it was checked |
|---|---|---|
| 1 Recommendations need data | Yes | The code refuses to create a finding without evidence, dates, files and a formula |
| 2 "Together" is not "because" | Yes | No screen claims a cause. Every finding says "Possible reasons, not proven" and lists other explanations |
| 3 Code does the maths | Yes | Every formula is in `calculate.py` or the checks. The AI only picks from a list, and wrong numbers are blocked |
| 4 Missing data comes first | Yes, after fixes | Warnings stand above the results. The flower shop showed three weak spots (commas, purchases, closed days), now fixed |
| 5 The owner decides | Yes | Approve was clicked in a temporary copy. Of 78 files none changed, and one line was added to `decisions.csv` |

Also checked: the app never reads an answer file, and nothing is sent anywhere while the AI is off.

### Known limits, not fixed

- No check for discounts, for refunds of one product, or for members leaving one by one.
- "Now" is compared with the three months before, so a season can hide a problem or invent one.
- When rows are set aside, the warning counts the rows but does not say how much money is left out.
- The limits (50% margin, 8% waste, 2 people) suit a café. Another kind of business may need others.
- The Overview uses the code (FL11) when a product has no name in the cost file.
- The date check on questions cannot see times without a date, such as "last month" with a wrong month picked. Every
  answer starts with "Dates used:" for that reason.
- **Not tested at all:** a real AI, real business data, or a real person using the app.
