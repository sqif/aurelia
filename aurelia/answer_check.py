"""The code check on the AI's written answer. If it finds a problem, the answer is not shown.

The rules:
1. A finding must be quoted word for word. Our own code wrote it, so the AI only picks what to quote.
2. Every other sentence needs a figure our code supplied, in the right unit.
3. Every word must be on a short list (WORDS), or be the name of a measure or product. So "rent hurt
   profit" is stopped because "hurt" is not on the list. Nobody had to think of "hurt".
4. The sentence must name the measure, the product and (when there are several) the dates of its figure.
5. The words next to a figure must fit it: a profit is not a loss, a fall is not a rise, and "highest"
   must be the highest.
Rounding is allowed to whole AED. Rounding further needs a word such as "about".

What it CANNOT catch:
- figures swapped in a sentence that names more months, products or measures than it has figures
- a hint made only of allowed words ("with wages of AED 5,000, operating profit was only AED 900")
- a change put in the wrong one of the two months it compares ("fell by 5% in June", not July)
- a question the AI misunderstood: the dates used are shown first, so the reader can see it
- a true answer that leaves out something important
That is why our own figures, dates and files are always shown too.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from aurelia import overview

LONGEST_ANSWER = 1200  # characters


@dataclass(frozen=True)
class Fact:
    """One thing our code calculated. A fact with no measure is a sentence from a finding."""

    subject: str  # a product or stock item, or empty for the whole business
    measure: str
    text: str  # the figure, exactly as it is shown and sent
    period: str = ""


@dataclass(frozen=True)
class Figure:
    value: Decimal
    kind: str  # "AED", "%" or "" for a plain number
    sign: str
    about: bool
    shown: str
    words: str  # the words that belong to it
    called_change: bool  # "by AED 5", "a rise of AED 5" or "AED 5 higher"

    @property
    def signed(self):
        return -self.value if self.sign == "-" else self.value


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = (r"\b(?P<name>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?"
          r"|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b")
_DATE = re.compile(r"\b(?P<y1>20[0-9]{2})-(?P<m1>[0-9]{2})-(?P<d1>[0-9]{2})\b"
                   r"|(?:\b(?P<d2>[0-9]{1,2})(?:st|nd|rd|th)?\s)?" + _MONTH +
                   r"(?:\s(?P<d3>[0-9]{1,2})(?:st|nd|rd|th)?(?=,?\s20[0-9]{2}))?(?:,?\s(?P<y2>20[0-9]{2})\b)?"
                   r"|\b(?:[Ii]n|[Ff]or|[Oo]f|[Dd]uring|[Ss]ince)\s(?P<y3>20[0-9]{2})\b")
_FIGURE = re.compile(
    r"(?P<about>\b(?:about|around|roughly|approximately|nearly|almost)\s+)?"
    r"(?<![\w.,])(?P<s1>[-+])?(?P<aed1>AED\s*)?(?P<s2>[-+])?"
    r"(?P<number>(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)"
    r"(?:\s?(?P<scale>thousand|million|billion|k|m|bn)\b)?"
    r"(?:\s?(?P<percent>%|percent\b|per cent\b)|\s?(?P<aed2>AED|dirhams?)\b)?(?![\w%]|[.,][0-9])",
    re.IGNORECASE)
_SCALE = {"thousand": 3, "k": 3, "million": 6, "m": 6, "billion": 9, "bn": 9}

# The only ordinary words an answer may use. No word here can claim a cause, give advice or describe an
# action, and "not", "yes" and "no" are left out because code cannot tell whether they are true.
WORDS = set("""
a an the this that these it its there which is are was were be been has have had
in on of for to from at with and or but than between during by
your our you we café cafe business shop
total overall together amount figure value figures respectively also only
month months period product products item items sold earned
change changed changes compared went
rose risen rise rising increase increased increases up higher more grew grown growth
fell fallen fall falling decrease decreased decreases down lower less fewer drop dropped declined decline
highest most best top largest biggest greatest lowest least worst smallest
profit loss losses lost negative minus
""".split())
_PUNCTUATION = " ,.:;()'\"!?-/&"

_UP = re.compile(r"\b(rose|risen|ris(?:e|ing)|increas\w+|up|higher|more|gr[eo]w\w*)\b", re.IGNORECASE)
_DOWN = re.compile(r"\b(fell|fall\w*|decreas\w+|down|lower|less|fewer|drop\w*|declin\w+)\b", re.IGNORECASE)
_LOSS = re.compile(r"\b(loss|losses|lost|negative|minus)\b", re.IGNORECASE)
_BEST = re.compile(r"\b(best|top)\b", re.IGNORECASE)
_WORST = re.compile(r"\b(worst|lowest)\b", re.IGNORECASE)
_BIGGEST = re.compile(r"\b(highest|most|largest|biggest|greatest)\b", re.IGNORECASE)
_SMALLEST = re.compile(r"\b(least|smallest)\b", re.IGNORECASE)
# "AED 50 lower": the word belongs to the figure before it, unless another figure follows ("AED 90, down 5%").
_WORD_AFTER = re.compile(r"\s+(higher|lower|more|less|fewer|up|down)\b"
                         r"(?!\s*(?:by\s*)?(?:about\s*)?(?:AED\s*)?[-+]?[0-9])", re.IGNORECASE)
_CALLED_A_CHANGE = re.compile(r"\b(?:by|(?:" + _UP.pattern + "|" + _DOWN.pattern + r")(?:\s+of)?)\s*$", re.IGNORECASE)
_RATE = re.compile(r"\ba (?:day|week|month|year)\b", re.IGNORECASE)
_NO_CHANGE = re.compile(r"\bno change\b", re.IGNORECASE)
_SAME_TIME = re.compile(r"\b(?:happened )?at the same time(?: as)?\b", re.IGNORECASE)


def problems(answer, facts, periods, names):
    """Everything wrong with the answer, for our own log. Empty means it may be shown.

    names are the product, stock and expense names that were sent. A number inside a name is not a figure.
    """
    if not answer.strip():
        return ["the answer is empty"]
    found = ["the answer is too long"] if len(answer) > LONGEST_ANSWER else []
    if overview.unit() != "AED" and re.search(r"\b(?:AED|dirhams?)\b", answer, re.IGNORECASE):
        found.append("a currency that is not the business's own")
    supplied = _Supplied(facts, periods, _Marks(names))
    quoting = set()  # the sentences of the finding that is being quoted
    for sentence in _sentences(supplied.marks.hide(_plain(answer))):
        if _bare(sentence) in supplied.findings:
            quoting = supplied.findings[_bare(sentence)]
        elif _bare(sentence) not in quoting:
            quoting = set()
            found += _sentence_problems(sentence, supplied)
    return found


class _Supplied:
    """What our code supplied, read once."""

    def __init__(self, facts, periods, marks):
        self.marks = marks
        self.facts = [fact for fact in facts if fact.measure]
        self.read = [(fact, own) for fact in self.facts for own in _read(_plain(fact.text))]
        self.dates = [d for part in (*periods, *(f.period for f in self.facts)) for d in dates(part)]
        self.several = len({f.period for f in self.facts if f.period}) > 1
        self.words = WORDS.union(*(_words(f.measure) for f in self.facts))
        measures = sorted({_base(f) for f in self.facts}, key=len, reverse=True)
        self.measures = re.compile("|".join(re.escape(m).replace("profit", "(?:profit|loss)") for m in measures)
                                   or "(?!)", re.IGNORECASE)

        # A finding is quoted from its first sentence on: "The cost has been higher since May" alone could be
        # about any product. Two facts with the same title belong to the same finding.
        self.findings, by_title = {}, {}
        for text in (marks.hide(_plain(f.text)) for f in facts if not f.measure):
            sentences = [_bare(part) for part in _sentences(text)]
            finding = by_title.setdefault(sentences[0].partition(":")[0], set())
            finding.update(sentences)
            self.findings[sentences[0]] = finding


def _sentence_problems(sentence, supplied):
    said_dates = dates(sentence)
    found = [f"a date that is not in the figures: {_show(d)}" for d in said_dates
             if not any(_within(d, known) for known in supplied.dates)]

    figures = _read(sentence)
    named = [fact for fact in supplied.facts if _about(fact, sentence, said_dates, supplied)]
    candidates = [[(fact, own) for fact, own in supplied.read if fact in named and _same(said, own)]
                  for said in figures]
    dated = [n for n, facts in enumerate(candidates) if any(not _is_change(fact) for fact, _ in facts)]
    here = [pair for n in dated for pair in candidates[n] if not _is_change(pair[0])]
    products = [ch for ch in sentence if ch in supplied.marks.mark.values()]
    measures = [m.casefold().replace("loss", "profit") for m in supplied.measures.findall(sentence)]

    def in_order(n, fact):
        """"AED 5 in June and AED 6 in July": with as many months as figures, the first belongs to the first."""
        if len(measures) == len(figures) and measures[n] != _base(fact).casefold():
            return False
        product = supplied.marks.mark.get(fact.subject.casefold())
        if fact.subject and len(products) == len(figures) and products[n] != product:
            return False
        if n not in dated or _is_change(fact) or not fact.period or len(said_dates) != len(dated):
            return True
        return any(_overlaps(said_dates[dated.index(n)], known) for known in dates(fact.period))

    used, directions = False, {}
    for n, said in enumerate(figures):
        match = next((fact for fact, own in candidates[n]
                      if in_order(n, fact) and _fits(said, own, fact, supplied, here, directions)), None)
        if match:
            used = True
            key = (match.subject, _base(match))
            directions[key] = _direction(said.words) or directions.get(key)
        else:
            found.append(f"a figure that was not supplied, or is described wrongly: {said.shown}")

    if any(fact.text == "no change" for fact in named) and _NO_CHANGE.search(sentence):
        used, sentence = True, _NO_CHANGE.sub(" ", sentence)
    if not used:
        found.append("a sentence with no supplied figure, or a finding that is not quoted word for word")
    if _RATE.search(sentence):
        found.append("it turns a total into an amount per day, week, month or year")

    rest = _FIGURE.sub(" ", _DATE.sub(" ", _SAME_TIME.sub(" ", sentence)))
    found += [f"a word that is not on the list: {word}" for word in sorted(_words(rest) - supplied.words)]
    found += [f"a sign that is not allowed: {ch}" for ch in sorted(set(rest))
              if not (ch.isalpha() or ch in _PUNCTUATION or "\ue000" <= ch <= "\uf8ff")]
    return found


def dates(text):
    """(year, month, day) for every date in the text. A part that is not written is None."""
    found = []
    for match in _DATE.finditer(_plain(text)):
        part = match.groupdict()
        name = part["name"]
        year = part["y1"] or part["y2"] or part["y3"]
        month = int(part["m1"]) if part["m1"] else MONTHS.index(name[:3]) + 1 if name else None
        day = part["d1"] or part["d2"] or part["d3"]
        found.append((int(year) if year else None, month, int(day) if day else None))
    return found


class _Marks:
    """Swaps each name for one special character, so words and digits inside names are not checked."""

    def __init__(self, names):
        ordered = sorted(set(names), key=len, reverse=True)  # "Spanish Latte" before "Latte"
        self.mark = {name.casefold(): chr(0xE000 + n) for n, name in enumerate(ordered)}
        self.pattern = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, ordered)) + r")s?(?!\w)",
                                  re.IGNORECASE) if ordered else None

    def hide(self, text):
        text = re.sub("[\ue000-\uf8ff]", " ", text)
        return self.pattern.sub(lambda m: self.mark[m.group(1).casefold()], text) if self.pattern else text


def _plain(text):
    text = re.sub(rf"\b{re.escape(overview.unit())}\b", "AED", text)  # the rules below call every currency AED
    text = text.replace("\u2212", "-").replace("\u2019", "'")
    return re.sub(r"[ \t\u00a0\u202f]+", " ", re.sub("[\u2010-\u2015]", " - ", text))


def _sentences(text):
    return [part for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def _bare(sentence):
    return sentence.strip(" .!?").casefold()


def _words(text):
    return {re.sub(r"'s?$", "", word) for word in re.findall(r"[^\W\d_][^\W\d_']*", text.lower())}


def _read(text):
    """The figures in the text, each with the words that belong to it: those since the figure before it.

    Words after the last figure belong to the last figure. Dates are skipped.
    """
    text = _DATE.sub(" ", text)
    figures, start = [], 0
    matches = list(_FIGURE.finditer(text))
    for n, m in enumerate(matches):
        before = text[start:m.start()]
        after = _WORD_AFTER.match(text, m.end())
        start = after.end() if after else m.end()
        words = before + " | " + (after.group() if after else "") + (text[start:] if n == len(matches) - 1 else "")
        written = Decimal(m["number"].replace(",", ""))
        kind = "%" if m["percent"] else "AED" if m["aed1"] or m["aed2"] else ""
        called_change = bool(after) or bool(_CALLED_A_CHANGE.search(before))
        figures.append(Figure(written.scaleb(_SCALE.get((m["scale"] or "").lower(), 0)), kind, m["s1"] or m["s2"] or "",
                              bool(m["about"]), m.group().strip(), words, called_change))
    return figures


def _same(said, own):
    """Is it the same number in the same unit? The sign is checked in _fits."""
    if said.kind != own.kind:
        return False
    if said.value == own.value:
        return True
    if said.kind == "AED" and said.value == own.value.quantize(Decimal(1), ROUND_HALF_UP):
        return True
    digits = said.value.normalize()
    step = Decimal(1).scaleb(digits.as_tuple().exponent)  # 69,000 is a figure in steps of 1,000
    return (said.about and len(digits.as_tuple().digits) >= 2
            and said.value == own.value.quantize(step, ROUND_HALF_UP))


def _direction(words):
    up, down = bool(_UP.search(words)), bool(_DOWN.search(words))
    return "?" if up and down else "+" if up else "-" if down else ""


def _is_change(fact):
    return fact.measure.startswith("Change in ")


def _base(fact):
    """'Change in Net sales (%)' and 'Net sales' are both about net sales."""
    return fact.measure.removeprefix("Change in ").removesuffix(" (%)")


def _fits(said, own, fact, supplied, here, directions):
    """Do the words next to the figure say the same as our own figure?"""
    if said.sign and said.sign != own.sign:
        return False
    loss, direction = bool(_LOSS.search(said.words)), _direction(said.words)
    if _is_change(fact):
        direction = direction or directions.get((fact.subject, _base(fact)), "")
        described = direction == own.sign or not direction and said.sign and "chang" in said.words.lower()
        ranked = any(m.search(said.words) for m in (_BEST, _WORST, _BIGGEST, _SMALLEST))
        return bool(described) and not loss and not ranked

    if said.called_change or loss and own.sign != "-" or own.sign == "-" and not (loss or said.sign):
        return False
    if direction and direction != _true_direction(fact, supplied, here):
        return False
    flip = loss  # the biggest loss is the lowest profit
    return all(_is_extreme(own, fact, supplied, which) for words, which in (
        (_BEST, max), (_WORST, min), (_BIGGEST, min if flip else max), (_SMALLEST, max if flip else min))
        if words.search(said.words))


def _true_direction(fact, supplied, here):
    """Did this measure go up or down? Known from a supplied change, or from two dated figures in the sentence."""
    signs = {own.sign for f, own in supplied.read
             if _is_change(f) and (f.subject, _base(f)) == (fact.subject, fact.measure)}
    if signs:
        return signs.pop() if len(signs) == 1 else ""
    dated = sorted({(dates(f.period)[0], own.signed) for f, own in here
                    if (f.subject, f.measure) == (fact.subject, fact.measure) and len(dates(f.period)) == 1},
                   key=lambda pair: [part or 0 for part in pair[0]])
    if len(dated) != 2 or dated[0][1] == dated[1][1]:
        return ""
    return "+" if dated[1][1] > dated[0][1] else "-"


def _is_extreme(own, fact, supplied, which):
    """Is this the highest (or lowest) of the figures it can be fairly compared with?"""
    group = [o.signed for f, o in supplied.read if f.measure == fact.measure and bool(f.subject) == bool(fact.subject)
             and (f.period == fact.period if fact.subject else len(dates(f.period)) == len(dates(fact.period)))]
    return len(group) > 1 and own.signed == which(group)


def _about(fact, sentence, said_dates, supplied):
    """Does the sentence name the product, the measure and the dates of this fact?"""
    if fact.subject and supplied.marks.mark.get(fact.subject.casefold(), fact.subject) not in sentence:
        return False
    words = _words(sentence)
    if "loss" in words:
        words.add("profit")  # "an operating loss" is an operating profit below zero
    if not _words(_base(fact)) <= words:
        return False
    own = dates(fact.period)
    if not own or not (said_dates or supplied.several):
        return True
    return any(_overlaps(said, known) for said in said_dates for known in own)


def _within(said, known):
    return all(s is None or s == k for s, k in zip(said, known))


def _overlaps(said, known):
    return all(s is None or k is None or s == k for s, k in zip(said, known))


def _show(when):
    year, month, day = when
    return " ".join(str(part) for part in (day, MONTHS[month - 1] if month and month <= 12 else month, year) if part)
