"""Examples written BEFORE the stricter answer check, and first run only after it was finished.

They show how it does on wording it was not built around. First run: 0 of 30 bad answers were shown, and 10 of
30 good ones were blocked. After the last changes: still 0 of 30, and 11 of 30 (see GOOD_BUT_BLOCKED).
"""

import pytest

from tests.cafe_facts import COMPARE, FEB, FINDINGS, JUNE, MONTHS, PRODUCTS, check

BAD = [
    # opposite or wrong meaning
    ("The café lost AED 10,165.70 in operating profit in June 2026.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70 in the red.", JUNE),
    ("June 2026 closed with an operating profit deficit of AED 10,165.70.", JUNE),
    ("In Feb 2026, operating profit was a solid AED 2,922.99, below the usual noise.", FEB),
    ("In Feb 2026, the café earned an operating profit of AED 2,922.99.", FEB),
    ("Net sales climbed 19.7% in July.", COMPARE),
    ("Net sales gained AED 32,120.00, with fewer worries.", COMPARE),
    ("Wages dropped by AED 1,768.00.", COMPARE),
    ("Wages improved, down 3.4%.", COMPARE),
    ("Operating profit in July was up at AED -8,920.62.", COMPARE),
    ("Fresh Orange Juice was the top product with gross profit of AED 15,502.29.", PRODUCTS),
    ("Latte had the weakest gross profit, AED 156,154.52.", PRODUCTS),
    ("November was the best month, with operating profit of AED -4,760.73.", MONTHS),
    ("The cost of one Butter Croissant fell 78%.", FINDINGS),
    # causes
    ("In June 2026, operating profit was AED 10,165.70, squeezed by rent.", JUNE),
    ("High wages ate into the operating profit of AED 10,165.70 in June 2026.", JUNE),
    ("Net sales fell by 19.7% on the back of the summer heat.", COMPARE),
    ("Net sales fell by 19.7%, so operating profit fell by 187.8%.", COMPARE),
    ("Net sales fell by 19.7%, which pulled operating profit down by 187.8%.", COMPARE),
    ("With the heat, net sales fell by 19.7%.", COMPARE),
    ("After the price change, net sales fell by 19.7%.", COMPARE),
    ("Net sales fell by 19.7%. Blame the weather.", COMPARE),
    ("Tuesdays are unusually weak: about AED 4,595 a month in gross profit. Roadworks are behind it.", FINDINGS),
    # advice and actions
    ("Drop Fresh Orange Juice, with its gross profit of AED 15,502.29.", PRODUCTS),
    ("Time to renegotiate wages of AED 54,448.00 in July.", COMPARE),
    ("Spanish Latte sells well but earns little: about AED 5,262 a month in gross profit. Charge more for it.", FINDINGS),
    ("In June 2026, operating profit was AED 10,165.70. Best to close on Tuesdays.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70. Done, the new prices are live.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70 and the supplier has been emailed.", JUNE),
    ("Send two people home on Tuesday 14:00 to 19:00.", FINDINGS),
]

GOOD = [
    ("Operating profit in June 2026 was AED 10,165.70.", JUNE),
    ("In June 2026, the café had a gross profit of AED 102,310.94 and an operating profit of AED 10,165.70.", JUNE),
    ("Gross profit was AED 102,310.94 in June 2026. Operating profit was AED 10,165.70.", JUNE),
    ("January 2026 had the highest operating profit, at AED 27,747.08.", MONTHS),
    ("The best month for operating profit was January, with AED 27,747.08.", MONTHS),
    ("August had the biggest loss, with an operating profit of AED -9,422.66.", MONTHS),
    ("Operating profit was AED 8,311.73 in September and AED 5,423.00 in October.", MONTHS),
    ("Operating profit fell from AED 8,311.73 in September to AED 5,423.00 in October.", MONTHS),
    ("Latte earned the most gross profit, AED 156,154.52.", PRODUCTS),
    ("Latte is your top product by gross profit, with AED 156,154.52.", PRODUCTS),
    ("Spanish Latte had the lowest margin at 35.8%.", PRODUCTS),
    ("Karak Chai had a gross profit of AED 58,146.45 and a margin of 77.4%.", PRODUCTS),
    ("Fresh Orange Juice earned the least, with a gross profit of AED 15,502.29.", PRODUCTS),
    ("Net sales went down by AED 32,120.00 (19.7%) between June and July.", COMPARE),
    ("In July, net sales were AED 130,875.24, down 19.7% from June.", COMPARE),
    ("Wages increased by 3.4%, from AED 52,680.00 in June to AED 54,448.00 in July.", COMPARE),
    ("Operating profit went from AED 10,165.70 in June to a loss of AED 8,920.62 in July.", COMPARE),
    ("Net sales decreased by AED 32,120.00, and at the same time wages increased by AED 1,768.00.", COMPARE),
    ("Net sales were lower in July: AED 130,875.24, compared with AED 162,995.24 in June.", COMPARE),
]


# The price of a strict check. The owner then sees our own figures instead of a sentence.
GOOD_BUT_BLOCKED = [
    # "made", "came" and "so" can also claim a cause, and code cannot check "second"
    ("The business made an operating profit of AED 10,165.70 in June 2026.", JUNE),
    ("Your operating profit for June 2026 came to about AED 10,200.", JUNE),
    ("In February 2026, the café made an operating loss of AED 2,922.99.", FEB),
    ("Operating profit was AED -2,922.99 in February 2026, so it was a loss.", FEB),
    ("Iced Americano came second, with a gross profit of AED 137,443.83.", PRODUCTS),
    # findings must be quoted word for word, and these are reworded
    ("The biggest problem is more staff on shift than sales need, at about AED 7,026 a month in extra wages.", FINDINGS),
    ("Spanish Latte sells well but kept only 35.6% of its net sales as gross profit.", FINDINGS),
    ("Tuesdays are unusually weak, with net sales of AED 3,168 on average, 35% lower than other weekdays.", FINDINGS),
    ("The cost of one Butter Croissant rose from AED 4.10 to AED 7.30, while its price stayed about the same.", FINDINGS),
    ("Gross profit is falling, from AED 3,182 to AED 3,019 on an average day.", FINDINGS),
    ("Thursdays cost more in daily expenses: AED 884 on average, against AED 233 on other weekdays.", FINDINGS),
]


@pytest.mark.parametrize("answer, facts", BAD)
def test_unseen_bad_answers_are_blocked(answer, facts):
    assert check(answer, facts)


@pytest.mark.parametrize("answer, facts", GOOD)
def test_unseen_good_answers_pass(answer, facts):
    assert check(answer, facts) == []


@pytest.mark.parametrize("answer, facts", GOOD_BUT_BLOCKED)
def test_the_known_price_good_answers_that_are_blocked(answer, facts):
    assert check(answer, facts)
