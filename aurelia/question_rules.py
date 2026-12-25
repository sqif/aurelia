"""Two refusals that code decides, so they do not depend on the AI (step 9).

1. A question about the future is refused before anything is sent: AURELIA only knows the past.
2. When a question names dates ("Profit in Q2 2026?") and the AI picks other dates, there is no answer.

What this CANNOT see: times without a date in them ("Ramadan", "last month"), and years in words.
That is why every answer still starts with "Dates used:".
"""

import re

import pandas as pd

from aurelia.answer_check import MONTHS, _DATE

_TIME = r"(?:day|week|weekend|month|quarter|year|season|summer|winter|spring|autumn|ramadan|eid|christmas)s?"
_FUTURE = re.compile(
    r"\bwill\b(?! you\b)|\bwon't\b|\b(?:we|it|they|sales|profit|that|there)'ll\b|\bforecast\w*|\bpredict\w*|\bproject(?:ed|ions?)\b"
    r"|\bexpect\w*|\btomorrow\b|\bin (?:the )?future\b|\bupcoming\b|\brest of (?:the|this) (?:month|quarter|year)\b"
    rf"|\b(?:next|coming) (?:\w+ )?{_TIME}\b|\bgoing to (?:be|make|earn|sell|fall|rise|drop|grow|lose|happen|do|have|go)\b"
    r"|\bwhat (?:happens )?if\b|\bwould\b.*\bif\b|\bif\b.*\bwould\b")


def asks_about_the_future(question):
    return bool(_FUTURE.search(question.casefold().replace("\u2019", "'")))


# ---- Dates in the question ----

_DAY_FIRST = re.compile(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)\b")
_YEAR_FIRST = re.compile(r"\b(20\d\d)[/.-](\d{1,2})[/.-](\d{1,2})\b")
_MONTH_OF_YEAR = re.compile(r"\b(\d{1,2})[/.-](20\d\d)\b|\b(20\d\d)[/.-](\d{1,2})\b(?!\d)")
_QUARTER = re.compile(r"\b(?:q([1-4])|(first|second|third|fourth) quarter)\b(?:,? (?:of )?(20\d\d)\b)?", re.IGNORECASE)
_HALF = re.compile(r"\b(first|second) half (?:of )?(?:the year |year )?(20\d\d)?\b", re.IGNORECASE)
# A year, unless it is clearly an amount ("AED 2,026", "2026 items")
_YEAR = re.compile(r"(?<![\d.,])(?<!aed )(20\d\d)(?!\d|[.,]\d|%| (?:aed|dirhams?|items?|receipts?)\b)", re.IGNORECASE)
_THIS_YEAR = re.compile(r"\b(this|last|previous) year\b", re.IGNORECASE)
_TWO_DAYS = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s?(?:to|and|until|-|\u2013)\s?(?=(\d{1,2})(?:st|nd|rd|th)? ([A-Z][a-z]+)( 20\d\d)?)")

_PART = re.compile(r"\b(?:half|weeks?|weekends?|days?|start|beginning|end|early|late|middle|mid|first|last|summer|winter"
                   r"|spring|autumn|ramadan|eid|holidays?|mornings?)\b", re.IGNORECASE)
_FROM = re.compile(r"\b(?:since|from|after|onwards?|starting)\b", re.IGNORECASE)
_UNTIL = re.compile(r"\b(?:until|till|before|up to|by|to)\b", re.IGNORECASE)
_AFTER, _BEFORE = re.compile(r"\bafter\b", re.IGNORECASE), re.compile(r"\bbefore\b", re.IGNORECASE)


def tidy(question):
    """Month names with a capital letter, without mistaking "May I" or "march" (to walk) for a month."""
    text = question.replace("\u2019", "'")
    text = re.sub(r"\bMay (?=I\b|we\b)", "", text)
    text = re.sub(r"\b(jan|febr)uary|\b(april|june|july|august|(sept|nov|dec)ember|october)\b|\b(march|may)(?= 20\d\d)"
                  r"|(?<=\bin )(march|may)\b|(?<=\bfor )(march|may)\b|(?<=\bsince )(march|may)\b",
                  lambda m: m.group().capitalize(), text)
    return _TWO_DAYS.sub(lambda m: f"{m[1]} {m[3]}{m[4] or ''} to ", text)


def named_periods(question, first, last):
    """Every time the question names, in order. Each one is a list of possible (start, end) within the data.

    "June" can be any June in the data, and 3/4/2026 can be 3 April or 4 March.
    """
    text, found = tidy(question), []
    years = range(first.year, last.year + 1)

    def take(pattern, read):
        nonlocal text
        for m in pattern.finditer(text):
            spans = [(max(s, first), min(e, last)) for s, e in read(m) if s <= last and e >= first]
            if spans:
                found.append((m.start(), spans))
        text = pattern.sub(lambda m: " " * len(m.group()), text)

    take(_YEAR_FIRST, lambda m: _span(int(m[1]), int(m[2]), int(m[3])))
    take(_DAY_FIRST, lambda m: _span(int(m[3]), int(m[2]), int(m[1])) + _span(int(m[3]), int(m[1]), int(m[2])))
    take(_MONTH_OF_YEAR, lambda m: _span(int(m[2] or m[3]), int(m[1] or m[4])))
    take(_QUARTER, lambda m: [span for y in ([int(m[3])] if m[3] else years) for span in _quarter(y, m)])
    take(_HALF, lambda m: [span for y in ([int(m[2])] if m[2] else years) for span in _half(y, m[1])])
    take(_DATE, lambda m: _named_date(m, years))
    take(_THIS_YEAR, lambda m: _span(last.year - (m[1].lower() != "this")))
    take(_YEAR, lambda m: _span(int(m[1])))

    periods = [spans for _, spans in sorted(found, key=lambda pair: pair[0])]
    # "In 2026, how was June?" is about June, so a period that holds a smaller one is dropped.
    return [p for p in periods if not any(_holds(a, b) for q in periods if q is not p for a in p for b in q)]


def _span(year, month=None, day=None):
    """The first and last day, as a list. Empty when there is no such date."""
    try:
        start = pd.Timestamp(year, month or 1, day or 1)
    except ValueError:
        return []
    return [(start, start if day else start + (pd.offsets.MonthEnd(0) if month else pd.offsets.YearEnd(0)))]


def _quarter(year, match):
    number = int(match[1] or {"first": 1, "second": 2, "third": 3}.get(match[2].lower(), 4))
    return [(_span(year, 3 * number - 2)[0][0], _span(year, 3 * number)[0][1])]


def _half(year, which):
    month = 1 if which.lower() == "first" else 7
    return [(_span(year, month)[0][0], _span(year, month + 5)[0][1])]


def _named_date(match, years):
    part = match.groupdict()
    year = part["y1"] or part["y2"] or part["y3"]
    month = int(part["m1"]) if part["m1"] else MONTHS.index(part["name"][:3]) + 1 if part["name"] else None
    day = part["d1"] or part["d2"] or part["d3"]
    return [span for y in ([int(year)] if year else years) for span in _span(y, month, int(day) if day else None)]


def _holds(big, small):
    return big != small and big[0] <= small[0] and small[1] <= big[1]


# ---- Do the AI's dates fit? ----

def dates_fit(question, picks, first, last):
    """False when the question names dates and the AI picked other ones. picks were already checked."""
    named = named_periods(question, first, last)
    dated = [p for p in picks if p["calculation"] not in ("findings", "missing_data")]
    if not named or not dated:
        return True

    def period(pick, start="start", end="end"):
        return (pd.Timestamp(pick[start]) if pick[start] else first, pd.Timestamp(pick[end]) if pick[end] else last)

    text, used = tidy(question), []
    for pick in dated:
        now = period(pick)
        used.append(now)
        fits = _fits(now, named, text, first, last)
        if pick["calculation"] == "by_month":
            # Each month is shown on its own with its name, so extra months cannot be mixed up.
            fits = fits or all(any(_covers(now, span) for span in spans) for spans in named)
        elif pick["calculation"] == "compare":
            earlier = period(pick, "compare_start", "compare_end")
            used.append(earlier)
            other = _fits(earlier, named, text, first, last)
            fits = (fits or other) if len(named) == 1 else (fits and other)
        if not fits:
            return False
    # Every named time must be used. "Before June" ends the day before it, so touching counts too,
    # but not when two periods are compared ("compare April with the month before" must use April).
    day = pd.Timedelta(days=0 if any(p["calculation"] == "compare" for p in dated) else 1)
    return all(any(start <= span[1] + day and span[0] - day <= end for span in spans for start, end in used)
               for spans in named)


def _covers(big, small):
    return big[0] <= small[0] and small[1] <= big[1]


def _fits(picked, named, text, first, last):
    start, end = picked
    spans = [span for period in named for span in period]
    starts, ends, day = {s for s, _ in spans}, {e for _, e in spans}, pd.Timedelta(days=1)
    if start in starts and end in ends:
        return True  # one named period, or from one to another
    if _PART.search(text) and any(_covers(span, picked) for span in spans):
        return True  # "the first week of June": code cannot check which week, only that it is in June
    if _FROM.search(text) and end == last and start in starts:
        return True
    if _UNTIL.search(text) and start == first and end in ends:
        return True
    return bool(_AFTER.search(text) and start - day in ends) or bool(_BEFORE.search(text) and end + day in starts)
