"""Facts exactly as AURELIA supplied them for the fake café (2026-12-25), for testing the answer check."""

from aurelia.answer_check import Fact, problems

ALL = "1 Jan 2026 to 30 Nov 2026"
JUNE = [Fact("", "Gross profit", "AED 102,310.94", "Jun 2026"), Fact("", "Operating profit", "AED 10,165.70", "Jun 2026")]
FEB = [Fact("", "Operating profit", "AED -2,922.99", "Feb 2026")]
MONTHS = [Fact("", "Operating profit", text, f"{month} 2026") for month, text in (
    ("Jan", "AED 27,747.08"), ("Feb", "AED -2,922.99"), ("Mar", "AED 2,962.50"), ("Apr", "AED 20,622.77"),
    ("May", "AED 20,237.31"), ("Jun", "AED 10,165.70"), ("Jul", "AED -8,920.62"), ("Aug", "AED -9,422.66"),
    ("Sep", "AED 8,311.73"), ("Oct", "AED 5,423.00"), ("Nov", "AED -4,760.73"))]
PRODUCTS = [Fact(name, measure, text, ALL) for name, profit, margin in (
    ("Latte", "AED 156,154.52", "73.7%"), ("Iced Americano", "AED 137,443.83", "80.8%"),
    ("Spanish Latte", "AED 132,487.84", "35.8%"), ("Karak Chai", "AED 58,146.45", "77.4%"),
    ("Fresh Orange Juice", "AED 15,502.29", "43.2%")) for measure, text in (("Gross profit", profit), ("Margin", margin))]
COMPARE = [Fact("", "Net sales", "AED 162,995.24", "Jun 2026"), Fact("", "Operating profit", "AED 10,165.70", "Jun 2026"),
           Fact("", "Wages", "AED 52,680.00", "Jun 2026"), Fact("", "Net sales", "AED 130,875.24", "Jul 2026"),
           Fact("", "Operating profit", "AED -8,920.62", "Jul 2026"), Fact("", "Wages", "AED 54,448.00", "Jul 2026"),
           Fact("", "Change in Net sales", "AED -32,120.00"), Fact("", "Change in Net sales (%)", "-19.7%"),
           Fact("", "Change in Operating profit", "AED -19,086.32"), Fact("", "Change in Operating profit (%)", "-187.8%"),
           Fact("", "Change in Wages", "AED +1,768.00"), Fact("", "Change in Wages (%)", "+3.4%")]
FINDINGS = [Fact(subject, "", text) for subject, text in (
    ("", "Regular customers coming back less: Checked, nothing found."),
    ("", "More staff on shift than sales need at some times. From Sep 2026 to Nov 2026, there were 5 times in the week "
         "with at least one person more than the sales needed, for 2 hours or more in a row. The biggest was Tuesday "
         "14:00 to 19:00: 6.2 people on shift on average, 2.4 needed."),
    ("", "More staff on shift than sales need at some times: about AED 7,026 a month in extra wages. How sure: high."),
    ("Spanish Latte", "Spanish Latte sells well but earns little. From Sep 2026 to Nov 2026, Spanish Latte was among the "
     "better-selling products (5,253 sold), but it kept only 35.6% of its net sales as gross profit. Your limit is 50%, "
     "and all products together kept 61.2%."),
    ("Spanish Latte", "Spanish Latte sells well but earns little: about AED 5,262 a month in gross profit. How sure: high."),
    ("", "Tuesdays are unusually weak. From Sep 2026 to Nov 2026, Tuesdays brought in AED 3,168 of net sales on average. "
         "The other days from Monday to Friday brought in AED 4,897, so this is 35% lower. Days with no sales are left out."),
    ("", "Tuesdays are unusually weak: about AED 4,595 a month in gross profit. How sure: high."),
    ("", "Thursdays cost more in daily expenses. From Sep 2026 to Nov 2026, daily expenses averaged AED 884 on Thursdays "
         "and AED 233 on the other days from Monday to Friday, 3.8 times as much. The biggest part of the difference is in "
         "\"Urgent supply top-up\"."),
    ("Butter Croissant", "Butter Croissant costs more to make, but its price stayed the same. The cost of one Butter "
     "Croissant rose from AED 4.10 to AED 7.30 (78% more), while its price stayed about the same (AED 13.25 without "
     "VAT). The cost has been higher since 1 May 2026."),
    ("", "Gross profit is falling. On an average day, gross profit went from AED 3,182 (Jan 2026 to Mar 2026) to AED "
         "3,019 (Sep 2026 to Nov 2026), a fall of 5.1%. It happened at the same time as net sales per day went from "
         "AED 5,006 to AED 4,935, and margin from 63.6% to 61.2%."),
    ("", "Gross profit is falling: about AED 4,961 a month in gross profit. How sure: low."))]
NAMES = {f.subject for f in PRODUCTS + FINDINGS if f.subject} | {"Urgent supply top-up", "Rent"}


def check(answer, facts):
    return problems(answer, facts, [ALL], NAMES)
