"""The code check on the AI's written answer. No AI is used here: the sentences are typed in."""

import pytest

from aurelia.answer_check import Fact, problems

NAMES = ("Latte", "Spanish Latte", "Tea 500ml")
PERIODS = ("1 Jan 2026 to 30 Nov 2026",)
FACTS = [
    Fact("", "Gross profit", "AED 1,037,907.68"),
    Fact("", "Operating profit", "AED 69,443.10"),
    Fact("", "Margin", "62.4%"),
    Fact("Latte", "Net sales", "AED 5,000.00"),
    Fact("Latte", "Items sold", "250"),
    Fact("Spanish Latte", "Net sales", "AED 7,250.50"),
    Fact("", "Wages", "AED 51,000.00", "Mar 2026"),
    Fact("", "Change in Net sales", "-5.1%"),
    Fact("", "Change in Receipts", "+19.5%"),
]


def check(answer, facts=FACTS):
    return problems(answer, facts, PERIODS, NAMES)


@pytest.mark.parametrize("answer", [
    "Gross profit was AED 1,037,907.68 from 1 January 2026 to 30 November 2026.",
    "Gross profit was AED 1,037,908 and the margin was 62.4%.",
    "Operating profit was about AED 69,000.",
    "Gross profit was about AED 1.04 million.",
    "Gross profit was around 1,040 thousand AED.",
    "Latte had net sales of AED 5,000 and 250 items sold.",
    "In March, wages were AED 51,000.00.",
    "Net sales fell by 5.1%.",
    "Net sales changed by -5.1%.",
    "Receipts rose 19.5 percent.",
    "Tea 500ml is on the menu. Margin was 62.4%.",
    "It happened at the same time as other changes.",
])
def test_true_answers_pass(answer):
    assert check(answer) == []


@pytest.mark.parametrize("answer", [
    "Gross profit was AED 1,200,000.",  # invented
    "Operating profit was AED 69,000.",  # rounded, but does not say "about"
    "Gross profit was about AED 1 million.",  # rounded too far
    "Operating profit was AED 69,443.11.",
    "Operating profit was 69,443.10.",  # no unit
    "The margin was AED 62.40.",  # right number, wrong unit
    "The margin was 62.4 percentage points.",
    "The margin was 624%.",
    "Operating profit was AED 1,037,907.68.",  # gross profit called operating profit
    "Latte had net sales of AED 7,250.50.",  # another product's figure
    "In April, wages were AED 51,000.",  # another month
    "In December 2026, gross profit was AED 1,037,907.68.",
    "In 2025 gross profit was AED 1,037,907.68.",
    "Net sales rose by 5.1%.",  # it fell
    "Receipts fell by 19.5%.",  # it rose
    "Net sales doubled.",
    "Latte sold twice as much.",
    "About half of the profit came from Latte.",
    "There were twelve products.",
    "Gross profit was one million.",
    "Gross profit was $1,037,907.68.",
    "Gross profit was AED 1,037,907.68k.",
    "Gross profit was AED 10,37,907.68.",
    "Gross profit was AED ١٢٣.",  # digits from another alphabet
    "Net sales grew ½.",
    "Latte sold 3x more.",
])
def test_wrong_or_unclear_figures_are_caught(answer):
    assert check(answer)


@pytest.mark.parametrize("answer", [
    "Net sales fell by 5.1% because of Ramadan.",
    "The fall was caused by the heat.",
    "This led to lower profit.",
    "Profit fell due to wages.",
    "Wages are the reason profit fell.",
])
def test_a_claimed_cause_is_caught(answer):
    assert any("cause" in p for p in check(answer))


@pytest.mark.parametrize("answer", [
    "You should raise the price of Latte.", "I recommend fewer staff.", "Consider closing on Tuesdays.",
    "Try a cheaper supplier.", "I have changed the price of Latte.",
])
def test_the_ais_own_advice_or_action_is_caught(answer):
    assert any("advice" in p or "action" in p for p in check(answer))


@pytest.mark.parametrize("answer", ["", "  ", "Visit www.example.com", "![x](https://example.com/a)",
                                    "<b>Profit</b>", "word " * 500])
def test_empty_long_or_linking_answers_are_caught(answer):
    assert check(answer)


def test_a_loss_must_be_called_a_loss():
    facts = [Fact("", "Operating profit", "AED -500.00")]
    assert check("Operating profit was AED 500.00.", facts)
    assert check("Operating profit was AED -500.00.", facts) == []
    assert check("Operating profit was a loss of AED 500.", facts) == []


def test_with_several_periods_the_sentence_must_name_the_right_one():
    facts = [Fact("", "Net sales", "AED 100.00", "Mar 2026"), Fact("", "Net sales", "AED 200.00", "Apr 2026")]
    assert check("Net sales were AED 100 in March and AED 200 in April.", facts) == []
    assert check("Net sales were AED 100 in April.", facts)
    assert check("Net sales were AED 100.", facts)


def test_a_product_figure_needs_the_product_in_the_same_sentence():
    assert check("The best product had net sales of AED 7,250.50.")


def test_a_figure_inside_a_product_name_does_not_count_as_supplied():
    facts = [Fact("Tea 500ml", "Net sales", "AED 80.00")]
    assert check("Tea 500ml had net sales of AED 500.", facts)


def test_known_limits_of_the_check():
    """These are wrong, and the check cannot see it. The screen shows our figures next to every answer."""
    assert check("Gross profit is excellent.") == []  # an opinion with no figure
    assert check("After the new manager started, net sales fell by 5.1%.") == []  # a hinted cause
