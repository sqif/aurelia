"""The code check on the AI's written answer. If it finds a problem, the answer is not shown.

Every figure in the answer must be one our code supplied, in the right unit. The sentence must also
name what the figure is about: the measure, the product and (when there are several) the dates.
Rounding is allowed to whole AED. Rounding further needs a word such as "about".

What it CANNOT catch:
- two figures swapped inside one sentence that names both of them
- a wrong statement with no figure in it ("sales are excellent"), or a wrong word like "best"
- a hinted cause without a cause word ("after the new manager started, sales fell")
- a question that the AI misunderstood
That is why our own figures, dates and files are always shown next to the answer.
"""

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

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
    written: Decimal  # before "thousand" or "million" is applied
    shown: str


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = (r"\b(?P<name>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?"
          r"|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b")
_DATE = re.compile(r"\b(?P<y1>20[0-9]{2})-(?P<m1>[0-9]{2})-(?P<d1>[0-9]{2})\b"
                   r"|(?:\b(?P<d2>[0-9]{1,2})(?:st|nd|rd|th)?\s)?" + _MONTH +
                   r"(?:\s(?P<d3>[0-9]{1,2})(?:st|nd|rd|th)?(?=,?\s20[0-9]{2}))?(?:,?\s(?P<y2>20[0-9]{2})\b)?"
                   r"|\b(?:[Ii]n|[Dd]uring|[Ss]ince)\s(?P<y3>20[0-9]{2})\b")
_TIME = re.compile(r"\b[0-9]{1,2}:[0-9]{2}\b")
_FIGURE = re.compile(
    r"(?P<about>\b(?:about|around|roughly|approximately|nearly|almost)\s+)?"
    r"(?<![\w.,])(?P<s1>[-+])?(?P<aed1>AED\s*)?(?P<s2>[-+])?"
    r"(?P<number>(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)"
    r"(?:\s?(?P<scale>thousand|million|billion|k|m|bn)\b)?"
    r"(?:\s?(?P<percent>%|percent\b|per cent\b)|\s?(?P<aed2>AED|dirhams?)\b)?(?![\w%]|[.,][0-9])",
    re.IGNORECASE)
_SCALE = {"thousand": 3, "k": 3, "million": 6, "m": 6, "billion": 9, "bn": 9}

_NUMBER_WORDS = re.compile(
    r"\b(two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|twenty|thirty|forty|fifty|sixty|"
    r"seventy|eighty|ninety|zero|dozens?|hundreds?|thousands?|millions?|billions?|half|halves|halved|"
    r"doubl\w+|twice|tripl\w+|thrice|quarters?|thirds|a third|one third|[a-z]+fold)\b", re.IGNORECASE)
_CAUSE = re.compile(
    r"\b(because|caus(?:e|es|ed|ing)|due to|(?:led|leads|leading) to|thanks to|owing to|driven by|reasons?|"
    r"result(?:s|ed|ing)? (?:of|in|from)|as a result|explain(?:s|ed)?|why)\b", re.IGNORECASE)
_ADVICE = re.compile(
    r"\b(should|recommend\w*|suggest\w*|advi[sc]\w*|consider\w*|ought|must|needs? to|have to|could|try(?:ing)?|"
    r"let's)\b", re.IGNORECASE)
_ACTION = re.compile(r"\bI\b|\bI'(?:ve|m|ll|d)\b|\b[Aa]pproved\b|\b[Ww]e (?:have |'ve )?changed\b")
_LINK = re.compile(r"https?:|www\.|\]\(|[<>`]|\w\.(?:com|net|org|io|ae|co)\b", re.IGNORECASE)
_MONEY = re.compile(r"[$€£¥]|\b(?:USD|EUR|GBP|dollars?|euros?|pounds?)\b", re.IGNORECASE)
_DOWN = re.compile(r"\b(loss|lost|negative|minus|below|fell|fall\w*|down|drop\w*|lower|less|fewer|"
                   r"decreas\w+|declin\w+)\b", re.IGNORECASE)
_UP = re.compile(r"\b(rose|ris(?:e|en|es|ing)|up|higher|more|increas\w+|gr[eo]w\w*|gain\w*)\b", re.IGNORECASE)


def problems(answer, facts, periods, names):
    """Everything wrong with the answer, for our own log. Empty means it may be shown.

    names are the product, stock and expense names that were sent. A number inside a name is not a figure.
    """
    if not answer.strip():
        return ["the answer is empty"]
    found = []
    if len(answer) > LONGEST_ANSWER:
        found.append("the answer is too long")
    if _LINK.search(answer):
        found.append("it contains a link or page code")

    marks = _Marks(names)
    text = marks.hide(_plain(answer))
    for pattern, what in ((_CAUSE, "it claims a cause"), (_ADVICE, "it gives its own advice"),
                          (_ACTION, "it claims an action"), (_MONEY, "it uses another currency")):
        found += [f"{what}: {match.group()}" for match in pattern.finditer(text)]

    supplied = [(fact, marks.hide(_plain(fact.text))) for fact in facts]
    known_dates = [d for part in (*periods, *(f.period for f in facts), *(t for _, t in supplied))
                   for d in dates(part)]
    known_times = {time for _, t in supplied for time in _TIME.findall(t)}
    read = [(fact, figure) for fact, t in supplied for figure in _read(t)[0]]
    several = len({f.period for f in facts if f.period}) > 1

    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        in_sentence = dates(sentence)
        found += [f"a date that is not in the figures: {_show(d)}" for d in in_sentence
                  if not any(_within(d, known) for known in known_dates)]
        found += [f"a time that is not in the figures: {t}" for t in _TIME.findall(sentence) if t not in known_times]
        figures, rest = _read(sentence)
        for figure in figures:
            if not any(_same(figure, own, sentence) and _about(fact, sentence, in_sentence, marks, several)
                       for fact, own in read):
                found.append(f"a figure that was not supplied for this: {figure.shown}")
        found += [f"a number in words: {match.group()}" for match in _NUMBER_WORDS.finditer(rest)]
        if any(ch.isnumeric() for ch in rest):
            found.append("a number that cannot be read")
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
    text = text.replace("\u2212", "-").replace("\u2019", "'")
    return re.sub(r"[ \t\u00a0\u202f]+", " ", re.sub("[\u2010-\u2015]", " - ", text))


def _read(text):
    """The figures in the text, and what is left of the text without dates, times and figures."""
    text = _TIME.sub(" ", _DATE.sub(" ", text))
    figures = []
    for m in _FIGURE.finditer(text):
        written = Decimal(m["number"].replace(",", ""))
        kind = "%" if m["percent"] else "AED" if m["aed1"] or m["aed2"] else ""
        scale = _SCALE.get((m["scale"] or "").lower(), 0)
        figures.append(Figure(written.scaleb(scale), kind, m["s1"] or m["s2"] or "", bool(m["about"]), written,
                              m.group().strip()))
    return figures, _FIGURE.sub(" ", text)


def _same(said, own, sentence):
    """Is the figure in the answer this supplied figure?"""
    if said.kind != own.kind:
        return False
    if own.sign == "-" and said.sign != "-" and (said.sign or not _DOWN.search(sentence)):
        return False
    if own.sign == "+" and said.sign != "+" and (said.sign or not _UP.search(sentence)):
        return False
    if not own.sign and said.sign:
        return False
    if said.value == own.value:
        return True
    if said.kind == "AED" and said.value == own.value.quantize(Decimal(1), ROUND_HALF_UP):
        return True
    digits = said.value.normalize()
    step = Decimal(1).scaleb(digits.as_tuple().exponent)  # 69,000 is a figure in steps of 1,000
    return (said.about and len(digits.as_tuple().digits) >= 2
            and said.value == own.value.quantize(step, ROUND_HALF_UP))


def _about(fact, sentence, in_sentence, marks, several):
    """Does the sentence name the product, the measure and the dates of this fact?"""
    if fact.subject and marks.mark.get(fact.subject.casefold(), fact.subject) not in sentence:
        return False
    if not fact.measure:
        return True
    words = set(re.findall(r"\w+", sentence.lower()))
    if not set(re.findall(r"\w+", fact.measure.lower().removeprefix("change in "))) <= words:
        return False
    own = dates(fact.period)
    if not own or not (in_sentence or several):
        return True
    return any(_overlaps(said, known) for said in in_sentence for known in own)


def _within(said, known):
    return all(s is None or s == k for s, k in zip(said, known))


def _overlaps(said, known):
    return all(s is None or k is None or s == k for s, k in zip(said, known))


def _show(when):
    year, month, day = when
    return " ".join(str(part) for part in (day, MONTHS[month - 1] if month and month <= 12 else month, year) if part)
