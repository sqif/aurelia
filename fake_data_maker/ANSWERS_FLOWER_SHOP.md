# Answer key for Marigold Lane, the second fake business

**All of it is invented.** Marigold Lane is a flower shop in Sharjah that does not exist. AURELIA never reads this file.
Written and saved in Git on 2026-12-25 **before** AURELIA was run on these files.

**This is a weaker test than real data.** The same AI wrote AURELIA's checks and this data, and it had already read the
checks and the café's answers. Real files will be messy in ways nobody here thought of.

Data: 1 September 2025 to 30 November 2026, seed 909. Closed every Friday. Dates are written day first (31/12/2026).
Sizes below come from the clean rows, before the mess was added.

## Planted problems

| # | Problem | Size | Where it shows |
|---|---|---|---|
| F1 | Single Red Rose is the best-selling product but earns little | margin 27.5% (Sep to Nov 2026), all products about 54% | till, costs |
| F2 | Rose Bouquet costs rose twice; the price rose only a little | cost AED 46, 55 (1 Mar 2026), 66 (1 Aug 2026); price 120, then 126 from 1 Mar 2026 | till, costs |
| F3 | Many more lilies are thrown away from June 2026 | 32.5% of lilies used or thrown away, before: 9 to 14% | stock book |
| F4 | Wednesdays from 16:00 to 20:00 are weak | about AED 561 a day, the other working days about 1,240 | till |
| F5 | **Not in the nine checks:** Potted Orchids are brought back far more often since August 2026 | 25 of 185 (14%), before: 4 of 573 (1%) | till |
| F6 | An extra assistant on the quiet mornings of Sunday to Tuesday, 10:00 to 15:00, from April 2026 | 5 hours a day at AED 18 = about AED 1,170 a month | rota, till |
| F7 | Members come back less from the middle of August 2026 | receipts with a card: about 270 a month in autumn 2025, 224, 163 and 121 in Sep, Oct and Nov 2026 | till, member cards |

## Harmless look-alikes (should not be reported as problems)

| # | Looks like | Really is |
|---|---|---|
| N1 | Receipts get smaller from September 2026 (about AED 71 against 87 a year before) | The new Mini Posy (AED 15) brings about 25% **more** visitors, and profit does not fall |
| N2 | Very high sales from 10 to 14 February and 18 to 21 March, then a fall | Valentine's Day and Mother's Day |
| N3 | Sales fall from June to August 2026 | Summer |
| N4 | No sales on 65 Fridays | Closed on Fridays |
| N5 | 9 to 14% of roses, tulips and eucalyptus are thrown away | Normal for fresh flowers |
| N6 | Mondays have far higher expenses | The week's flowers are bought on Mondays |
| N7 | Chocolate Box has a low margin (44%) | It sells very little (about 23 a month) |
| N8 | Two stock counts are far too low (18 Jan and 11 Oct 2026) | Typing mistakes: the last digit is missing |
| N9 | A large trade licence bill in January | Once a year |

## Mess, and what a careful app should do

| File | Mess | A careful app |
|---|---|---|
| All | Different column names, extra columns; two files saved by an older Excel ("Rosé") | asks for the matching columns; reads é correctly |
| Till | 29 large prices with a comma ("2,400.00"), all real sales | reads them, or at least says how much money is left out |
| Till | 20 blank prices, 25 impossible dates (31/02), 11 quantities in words, 4 dates in 2062, 1 total line | sets them aside and says so |
| Till | 41 rows exported twice | counts them once |
| Till | 128 product codes in small letters (fl03) | sees they are the same product, or warns |
| Till | Bill numbers start again at 0001 every month | does not join bills of different days |
| Till | Till broken 12 to 14 July 2026 | warns about days with no sales |
| Costs | Every date can be read two ways (01/03/2026) | asks which comes first |
| Costs | No cost for Glass Vase | warns, never counts it as free |
| Bills | April 2026 rent was never entered; one amount is "to be confirmed" | does not show a full operating profit for those months |
| Bills | "Staff salaries" are in the rota too | does not count them twice |
| Bills | "Flower purchases" (AED 398,829) are the same flowers as the item costs | does not count them twice, or warns |
| Stock | No counts on 2, 9 and 16 August 2026 | does not treat unknown waste as zero |
| Rota | 2 to 8 February 2026 is missing; two shifts say "2 pm" | says wages are incomplete |
| Rota | One night shift, 22:00 to 02:00 on 14 February | counts 4 hours |
| Members | 6 cards not on the list, 1 member listed twice | warns, counts once |
| Members | The owner sends this file later than the others | says check 9 needs it, then runs |
