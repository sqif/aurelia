"""Shows the AI analyst's rules on the fake café, for free. Run it with:  python show_analyst.py

No real AI is used. A stand-in plays the AI's part: its words are written in this file.
Everything else is real: our code calculates the figures, refuses, and checks the answer.
"""

from aurelia import analyst, sample

JUNE = {"calculation": "total", "measures": ["gross_profit", "operating_profit"], "start": "2026-06-01",
        "end": "2026-06-30", "compare_start": "", "compare_end": "", "products": [], "check": 0}
QUESTIONS = [  # the question, and what the stand-in writes
    ("Did we make a profit in June 2026?",
     "Yes. In June 2026, gross profit was AED 102,310.94 and operating profit was AED 10,165.70."),
    ("What was our profit in December 2026?", "Profit was AED 12,000."),
    ("How good was June 2026?", "In June 2026, gross profit was AED 99,000.00."),
]


def stand_in(answer):
    def ai(system, data, schema):
        return {"answers_question": True, "answer": answer} if "facts" in data else {"calculations": [JUNE]}
    return ai


def show(question, answer):
    print(f"\nQUESTION: {question}")
    print(f"{answer.status.upper()}: {answer.text}")
    if answer.facts:
        print("  Our figures:")
    for fact in answer.facts:
        print(f"    {' '.join(p for p in (fact.subject, fact.measure, fact.period) if p)}: {fact.text}")
    for used in answer.evidence:
        print("  Evidence: " + ", ".join(f"{name} ({rows:,} rows)" for name, rows in used.files))
    for note in answer.notes:
        print(f"  Note: {note}")


def main():
    print("FAKE DATA: this cafe does not exist. STAND-IN AI: its words are written by us, and nothing is sent.")
    sales, costs = sample.load_sample()
    business = analyst.load_business(sales, costs, sample.load_others())
    for question, written in QUESTIONS:
        show(question, analyst.ask(question, business, stand_in(written)))


if __name__ == "__main__":
    main()
