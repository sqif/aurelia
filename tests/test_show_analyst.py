"""The demo must say it is fake, and show one answered, one refused and one blocked question."""

import show_analyst


def test_the_demo_shows_all_three_outcomes(capsys):
    show_analyst.main()
    printed = capsys.readouterr().out
    assert "FAKE DATA" in printed and "STAND-IN AI" in printed
    answered, refused, blocked = printed.split("QUESTION: ")[1:]
    assert "ANSWERED" in answered and "10,165.70" in answered and "Jun 2026" in answered and "sales.csv" in answered
    assert "REFUSED" in refused and "sales.csv covers 1 Jan 2026 to 30 Nov 2026" in refused and "AED" not in refused
    assert "BLOCKED" in blocked and "99,000" not in blocked and "AED 102,310.94" in blocked
