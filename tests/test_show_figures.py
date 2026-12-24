"""The printed summary must show the same figures as calculate.py."""

import show_figures
from aurelia import calculate


def test_summary_shows_the_calculated_figures(capsys):
    show_figures.main()
    printed = capsys.readouterr().out
    total = calculate.total(show_figures.sample_lines()[0])
    assert "FAKE DATA" in printed
    assert "Before rent, wages and other expenses" in printed
    assert f"{total['net_sales']:,.2f}" in printed
    assert f"{total['gross_profit']:,.2f}" in printed
    assert "Karak Chai" in printed
