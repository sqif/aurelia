"""The step 3 example, worked out by hand (by Claude, not yet by the project owner) before
the code was run on it.

Net sales = quantity x price / 1.05. A latte costs 6.00 to make, then 8.00 from 10 March.

Row  Sale                Net sales                Item cost        Gross profit
1    2 lattes, 8 March   2 x 21.00 / 1.05 = 40    2 x 6.00 = 12    28
2    3 karaks, 9 March   3 x 10.50 / 1.05 = 30    3 x 2.00 =  6    24
3    1 latte, 10 March   1 x 21.00 / 1.05 = 20    1 x 8.00 =  8    12
4    2 karaks, 12 March  2 x 10.50 / 1.05 = 20    2 x 2.00 =  4    16
5    3 lattes, 12 March  3 x 21.00 / 1.05 = 60    3 x 8.00 = 24    36
Total                                      170               54   116

VAT: customers paid 178.50, and 178.50 - 170.00 = 8.50
Margin: 116 / 170 x 100 = 68.24%
"""

import pytest

from aurelia import calculate
from test_calculate import lines_for

SALES = """receipt_id,sold_at,product_id,quantity,unit_price_aed
1,2026-03-08 09:00,LATTE,2,21.00
2,2026-03-09 09:00,KARAK,3,10.50
3,2026-03-10 09:00,LATTE,1,21.00
4,2026-03-12 09:00,KARAK,2,10.50
5,2026-03-12 09:00,LATTE,3,21.00
"""

COSTS = """product_id,product_name,category,unit_cost_aed,effective_from
LATTE,Latte,Coffee,6.00,2026-03-01
LATTE,Latte,Coffee,8.00,2026-03-10
KARAK,Karak,Tea,2.00,2026-03-01
"""


def test_every_row_matches_the_hand_calculation():
    lines = lines_for(SALES, COSTS)
    assert list(lines["net_sales"]) == pytest.approx([40, 30, 20, 20, 60])
    assert list(lines["item_cost"]) == pytest.approx([12, 6, 8, 4, 24])
    assert list(lines["gross_profit"]) == pytest.approx([28, 24, 12, 16, 36])


def test_totals_match_the_hand_calculation():
    total = calculate.total(lines_for(SALES, COSTS))
    assert total["net_sales"] == pytest.approx(170)
    assert total["vat"] == pytest.approx(8.50)
    assert total["item_cost"] == pytest.approx(54)
    assert total["gross_profit"] == pytest.approx(116)
    assert total["margin_pct"] == pytest.approx(68.24, abs=0.005)
