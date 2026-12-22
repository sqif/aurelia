# Answer key for Creekside Coffee

**Spoilers.** The app never reads this folder. Build steps 3 to 8 must not open it.
It is for step 9, to mark what AURELIA found and missed.

Data: 1 January to 30 November 2026, seed 2026. All of it is invented.

## Hidden problems

| # | Problem | Where it shows | How it was made | Plan check |
|---|---|---|---|---|
| H1 | Spanish Latte is the best seller but earns a low margin (about 36% against 60-80% for other coffees) | sales, item_costs | unit cost 13.40 on a price of 22 | 1 |
| H2 | Butter Croissant cost rose twice while its price stayed at 14 | item_costs | 4.10, then 5.60 from 1 May, then 7.30 from 1 Sep | 3 |
| H3 | Spending per receipt falls from September while receipt numbers stay normal (fewer people add food) | sales | chance of food drops from 52% to about 26% | 4 |
| H4 | Profit is lower in October and November than in April to June | sales, item_costs | mostly the result of H2 and H3 | 2 |
| H5 | Tuesdays are much weaker than other days, with the same staff | sales | day factor 0.68 | 5 |
| H6 | Thursdays have a regular extra cost ("Urgent supply top-up", about AED 640) | expenses | every Thursday | 6 |
| H7 | Too many staff on Monday to Thursday afternoons (14:00-19:00), from 23 March | staff_shifts, sales | three extra five-hour shifts | 7 |
| H8 | Milk waste jumps from about 2% to about 18% from 1 August | inventory | wasted_qty raised | 8 |
| H9 | Coffee beans do not add up from June (closing is below opening + received - used - wasted) | inventory | 0.25-0.6 kg missing on about 40% of days | 8 |
| H10 | 75 regular members (C0001-C0075) come back less and less from September | customers, sales | their visit weight fades; other members keep coming | 9 |
| H11 | **Not in the nine checks:** from July, about 45% of receipts after 20:00 are charged 25% below menu price | sales (unit_price_aed) | unrecorded discounts | none |

## Harmless look-alikes (should not be reported as problems)

| # | Looks like | Really is |
|---|---|---|
| L1 | Sales falling and daytime hours collapsing, 18 Feb to 19 Mar | Ramadan: trade moves to the evening |
| L2 | Sales falling in July and August | Summer, and it recovers in September |
| L3 | Big expense days on the 1st of each month | Monthly bills dated on the 1st (`covers` = month) |
| L4 | Huge spikes on 9 Feb and 23 June expenses | One-off trade licence renewal and equipment repair |
| L5 | Higher utilities June to September | Air conditioning |
| L6 | Higher staff cost Friday to Sunday | Those days really are busier |
| L7 | Fresh Orange Juice has a low margin (about 43%) | It sells very little, so little money is involved |
| L8 | Croissants are wasted more than other stock | Normal for fresh food, steady all year |
| L9 | Many members join in early November and do not return | A sign-up offer, not regulars leaving |
| L10 | One day with a very large sale (16 April) | A single office catering order |
| L11 | No sales on 20 March and 12 May | Café closed (Eid morning, maintenance) |
| L12 | A few negative quantities | Ordinary refunds |

Note for step 9: H11 also pulls spending per receipt down a little, and part of H4 comes from it.
