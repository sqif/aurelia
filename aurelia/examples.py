"""The example questions on the "Ask AURELIA" screen, shown while the AI is switched off.

WE wrote these answers. No AI did. They go through the real analyst.ask(), so the figures, the
refusals and the check on the words are all real. Only the AI's two replies are stood in for:
  "picks"    what it would choose from our fixed list
  "written"  the words it would write

To replace them with real recorded answers later: paste the AI's two replies into "picks" and
"written", and change LABEL.
"""

LABEL = "Example written by us, not by an AI."


def _pick(calculation, measures=(), start="", end=""):
    return {"calculation": calculation, "measures": list(measures), "start": start, "end": end,
            "compare_start": "", "compare_end": "", "products": [], "check": 0}


_JUNE = [_pick("total", ["gross_profit", "operating_profit"], "2026-06-01", "2026-06-30")]

EXAMPLES = (
    {"question": "Did we make a profit in June 2026?",
     "about": "A simple question about one month.",
     "picks": _JUNE,
     "written": "In June 2026, gross profit was AED 102,310.94 and operating profit was AED 10,165.70."},
    {"question": "Which product earned the most gross profit?",
     "about": "A question that ranks the products.",
     "picks": [_pick("by_product", ["gross_profit"])],
     "written": "Latte earned the most gross profit: AED 156,154.52 from 1 Jan 2026 to 30 Nov 2026."},
    {"question": "Which problems should I look at first?",
     "about": "The answer quotes the two biggest findings word for word.",
     "picks": [_pick("findings")],
     "written": (
         "More staff on shift than sales need at some times. From Sep 2026 to Nov 2026, there were 5 times in "
         "the week with at least one person more than the sales needed, for 2 hours or more in a row. The "
         "biggest was Tuesday 14:00 to 19:00: 6.2 people on shift on average, 2.4 needed. More staff on shift "
         "than sales need at some times: about AED 7,026 a month in extra wages. How sure: high. "
         "Spanish Latte sells well but earns little. From Sep 2026 to Nov 2026, Spanish Latte was among the "
         "better-selling products (5,253 sold), but it kept only 35.6% of its net sales as gross profit. Your "
         "limit is 50%, and all products together kept 61.2%. Spanish Latte sells well but earns little: about "
         "AED 5,262 a month in gross profit. How sure: high.")},
    {"question": "What was our profit in December 2026?",
     "about": "The fake café has no sales for December, so AURELIA refuses instead of guessing.",
     "picks": _JUNE,  # never used: our code refuses before anything would be asked
     "written": ""},
    {"question": "How good was June 2026?",
     "about": "We wrote a wrong figure on purpose, so you can see the check stop it.",
     "picks": _JUNE,
     "written": "In June 2026, gross profit was AED 99,000.00."},
)


def stand_in(example):
    """Plays the AI's part for one example, so nothing is sent anywhere."""
    def ai(system, data, schema):
        if "facts" in data:
            return {"answers_question": True, "answer": example["written"]}
        return {"calculations": example["picks"]}
    return ai
