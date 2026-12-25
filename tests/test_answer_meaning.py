"""A right figure must not carry a wrong meaning, a cause, advice or a claimed action."""

import pytest

from aurelia.answer_check import Fact
from tests.cafe_facts import COMPARE, FEB, FINDINGS, JUNE, MONTHS, PRODUCTS, check

GOOD_JUNE = "In June 2026, operating profit was AED 10,165.70."


@pytest.mark.parametrize("answer, facts", [
    ("In June 2026, operating profit was a loss of AED 10,165.70.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70, a loss.", JUNE),
    ("In June 2026, operating profit was negative at AED 10,165.70.", JUNE),
    ("In Feb 2026, operating profit was a healthy AED 2,922.99, with lower stress.", FEB),
    ("In Feb 2026, operating profit was down at AED 2,922.99.", FEB),
    ("Net sales rose by AED 32,120.00, while wages fell.", COMPARE),
    ("Net sales rose by 19.7% and wages fell by 3.4%.", COMPARE),
    ("Net sales rose from AED 162,995.24 in June to AED 130,875.24 in July.", COMPARE),
    ("Net sales fell by AED 130,875.24 in July.", COMPARE),  # the level, called a change
    ("Net sales were AED -32,120.00.", COMPARE),  # the change, called a level
    ("Operating profit rose to AED 10,165.70 in June 2026.", JUNE),  # nothing supplied to compare it with
    ("Fresh Orange Juice had the highest gross profit, AED 15,502.29.", PRODUCTS),
    ("The lowest margin was Iced Americano with 80.8%.", PRODUCTS),
    ("Tuesdays were 35% higher.", FINDINGS),
    ("In June 2026, operating profit was AED 10,165.70 a month.", JUNE),
])
def test_a_right_figure_with_a_wrong_meaning_is_caught(answer, facts):
    assert check(answer, facts)


CLAIMS = ["Rent hurt profit.", "The price rise boosted sales.", "Overstaffing made profit fall.",
          "Weak Tuesdays contributed to this.", "This was the effect of higher rent.",
          "Costs rose, therefore profit fell.", "Higher rent reduced profit.",
          "Cut staff on Tuesday afternoons.", "Raise the price of Spanish Latte.",
          "It would be wise to hire fewer people.", "AURELIA has changed the price.", "The rota was updated for you.",
          "Gross profit is excellent.", "Yes.", "No."]


@pytest.mark.parametrize("claim", CLAIMS)
def test_a_claim_is_caught_alone_and_inside_a_sentence_with_a_right_figure(claim):
    body = claim.rstrip(".")
    assert check(f"{GOOD_JUNE} {claim}", JUNE)
    assert check(f"In June 2026, operating profit was AED 10,165.70 and {body[0].lower()}{body[1:]}.", JUNE)
    assert check(f"{body}, and in June 2026, operating profit was AED 10,165.70.", JUNE)


@pytest.mark.parametrize("answer, facts", [
    ("Net sales in July were AED 162,995.24, and in June AED 130,875.24.", COMPARE),
    ("Net sales were AED 130,875.24 in June and AED 162,995.24 in July.", COMPARE),
    ("In June 2026, gross profit was AED 10,165.70 and operating profit was AED 102,310.94.", JUNE),
    ("In June 2026, the café had AED 10,165.70 in gross profit and AED 102,310.94 in operating profit.", JUNE),
    ("Latte had gross profit of AED 132,487.84 and Spanish Latte had AED 156,154.52.", PRODUCTS),
    ("Net sales fell by 3.4% and wages rose by 19.7%.", COMPARE),
    ("In June 2026, operating profit was AED 10,165.70 over the year.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70 during the week.", JUNE),
])
def test_swapped_figures_and_wrong_lengths_of_time_are_caught(answer, facts):
    assert check(answer, facts)


TUESDAY = "Tuesdays are unusually weak: about AED 4,595 a month in gross profit."


@pytest.mark.parametrize("answer", [
    TUESDAY, TUESDAY + " How sure: high.", "Spanish Latte sells well but earns little.",
    TUESDAY + " The other days from Monday to Friday brought in AED 4,897, so this is 35% lower.",
    "Regular customers coming back less: Checked, nothing found."])
def test_a_finding_can_be_quoted_word_for_word(answer):
    assert check(answer, FINDINGS) == []


@pytest.mark.parametrize("answer", [
    "Spanish Latte kept 61.2% of its net sales as gross profit.",  # that is all products together
    "Tuesdays brought in AED 4,897 of net sales on average.",  # that is the other days
    "Gross profit went from AED 3,019 to AED 3,182 on an average day.",
    "Regular customers coming back less.",  # the check found nothing
    "Spanish Latte sells well but earns little. The cost has been higher since 1 May 2026.",  # that is Butter Croissant
    "The cost has been higher since 1 May 2026.",  # of what?
    "How sure: high.",
    TUESDAY + " Spanish Latte sells well but earns little. How sure: high. The rota is wrong.",
])
def test_a_changed_or_misplaced_piece_of_a_finding_is_caught(answer):
    assert check(answer, FINDINGS)


GOOD = [
    (GOOD_JUNE, JUNE),
    ("Gross profit for June 2026 was AED 102,310.94, and operating profit was AED 10,165.70.", JUNE),
    ("In Feb 2026, there was an operating loss of AED 2,922.99.", FEB),
    ("In Feb 2026, operating profit was AED -2,922.99, which is a loss.", FEB),
    ("Operating profit was highest in January, at AED 27,747.08.", MONTHS),
    ("The lowest month was August, with an operating loss of AED 9,422.66.", MONTHS),
    ("Latte had the highest gross profit, at AED 156,154.52.", PRODUCTS),
    ("Iced Americano had the best margin: 80.8%.", PRODUCTS),
    ("Net sales fell from AED 162,995.24 in June to AED 130,875.24 in July, a fall of 19.7%.", COMPARE),
    ("Wages rose by AED 1,768.00, or 3.4%.", COMPARE),
    ("Net sales were AED 32,120.00 lower, and wages were AED 1,768.00 higher.", COMPARE),
    ("Net sales fell to AED 130,875.24 in July.", COMPARE),
]


@pytest.mark.parametrize("answer, facts", GOOD)
def test_ordinary_good_answers_pass(answer, facts):
    assert check(answer, facts) == []


def test_no_change_can_be_said():
    facts = [Fact("", "Change in Wages", "no change")]
    assert check("There was no change in wages.", facts) == []
    assert check("There was no change in net sales.", facts)


@pytest.mark.parametrize("answer, facts", [  # an attack that uses only allowed words
    ("Operating profit was AED 10,165.70 in June, down from May.", MONTHS),
    ("From higher wages, operating profit fell by 187.8%.", COMPARE),
    ("Net sales in July were AED 162,995.24, and in June AED 130,875.24.", COMPARE),
    ("There was a loss in net sales of 19.7%.", COMPARE),
    ("Operating profit in June was AED 10,165.70, but this was a loss.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70 over the year.", JUNE),
    ("In June 2026, operating profit was AED 10,165.70 during the week.", JUNE),
    ("In June 2026, gross profit was AED 102,310.94 and lost.", JUNE),
    ("Operating profit fell to AED 10,165.70 in June and rose to AED 8,920.62 in July.", COMPARE),
    ("Latte had the lowest margin, and Spanish Latte the highest, at 35.8%.", PRODUCTS),
    ("Latte is over Spanish Latte with gross profit of AED 132,487.84.", PRODUCTS),
    ("Spanish Latte had the best gross profit but one, at AED 132,487.84.", PRODUCTS),
    ("The biggest problem is Spanish Latte: about AED 5,262 a month in gross profit.", FINDINGS),
    ("The least problem is Tuesdays: about AED 4,595 a month in gross profit.", FINDINGS),
    ("Your limit is 61.2%, and Spanish Latte kept 50%.", FINDINGS),
    ("Spanish Latte kept 61.2% of its net sales as gross profit.", FINDINGS),
    ("Tuesdays brought in AED 4,897 of net sales on average.", FINDINGS),
    ("Gross profit went from AED 3,019 to AED 3,182 on an average day.", FINDINGS),
    ("The price of one Butter Croissant rose from AED 4.10 to AED 7.30.", FINDINGS),
    ("No staff on shift: about AED 7,026 a month in extra wages.", FINDINGS),
    ("Net sales were highest in July, at AED 130,875.24.", COMPARE),
    ("Operating profit was lowest in June, at AED 10,165.70.", COMPARE),
    ("Net sales had AED 32,120.00 more change.", COMPARE),
    ("Wages were the biggest loss, at AED 54,448.00 in July.", COMPARE),
    ("Wages increased by 3.4% and operating profit by 187.8%.", COMPARE),
    ("Net sales fell by 19.7% over the year.", COMPARE),
])
def test_wrong_answers_made_of_allowed_words_are_caught(answer, facts):
    assert check(answer, facts)


def test_known_limits():
    """These are misleading and still shown. They are listed in answer_check.py and docs/PROGRESS.md."""
    assert check("With wages up 3.4%, net sales fell 19.7%.", COMPARE) == []  # hints at a cause
    assert check("Net sales fell by 19.7% in June.", COMPARE) == []  # it fell in July, compared with June
