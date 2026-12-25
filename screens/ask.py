"""The "Ask AURELIA" screen. It does no maths: it only calls analyst.load_business and analyst.ask.

Questions, answers and names from uploaded files are shown with st.text or in a table, so nothing
in them is read as Markdown or HTML.
"""

import pandas as pd
import streamlit as st

from aurelia import analyst, claude_api, examples, sample, settings
from screens import shared

HEADLINES = {
    "answered": (st.success, "**Answered.**"),
    "refused": (st.warning, "**Refused.** No answer is given, for this reason:"),
    "blocked": (st.error, "**Blocked.** The written answer did not pass our code check, so it is not shown. "
                          "Below are only the figures our own code calculated."),
    "failed": (st.error, "**Failed.** Nothing was answered."),
}
SENT = """**Read this before your first question.** When you send a question, this is sent to Anthropic, the
company that makes the AI:

- your question as you typed it
- the dates your sales cover
- your product names
- figures AURELIA calculated, and what its checks found (this can name stock items and expense types)

Rows, files and the ids of receipts, customers and staff are not sent. **Do not type names of people.**
If these are a real business's files, its owner must agree first.
One question costs about 1.4 to 2.9 US cents (an estimate)."""


@st.cache_resource(show_spinner="Reading the fake café...")
def cafe():
    sales, costs = sample.load_sample()
    return analyst.load_business(sales, costs, sample.load_others())


@st.cache_resource(show_spinner="Working out the figures...")
def example_answer(n):
    """The real analyst.ask, with our stand-in in the AI's place."""
    example = examples.EXAMPLES[n]
    return analyst.ask(example["question"], cafe(), examples.stand_in(example))


def fingerprint(files):
    """Changes when any file or the VAT rate changes, so old answers are not shown for new files."""
    results = (files.sales, files.costs, *files.others.values())
    return (files.vat, *(int(pd.util.hash_pandas_object(r.clean, index=False).sum()) if r and r.can_continue else None
                         for r in results))


def show(question, answer):
    with st.container(border=True):
        st.caption("Question")
        st.text(question)
        box, headline = HEADLINES[answer.status]
        box(headline)

        first, _, rest = answer.text.partition("\n")
        if first.startswith("Dates used:"):
            st.info(first)  # our code wrote this line from dates only
        else:
            rest = answer.text
        if answer.status != "blocked":
            st.text(rest)

        if answer.facts:
            st.markdown("##### Our own figures")
            figures = [f for f in answer.facts if f.measure]
            if figures:
                table = pd.DataFrame({"Product": [f.subject for f in figures], "Figure": [f.measure for f in figures],
                                      "Dates": [f.period for f in figures], "Value": [f.text for f in figures]})
                st.dataframe(table.loc[:, (table != "").any()], hide_index=True)
            for fact in answer.facts:
                if not fact.measure:  # a sentence from a finding
                    st.text(fact.text)
        if answer.evidence:
            st.markdown("##### Evidence")
            for used in answer.evidence:
                st.text(f"{used.title}. Dates: {used.period}.")
                st.text("From " + ", ".join(f"{name} ({rows:,} rows)" for name, rows in used.files) + ".")
        if answer.notes:
            st.markdown("##### Notes")
            for note in answer.notes:
                st.text(note)
        if answer.reasons:
            st.markdown(f"##### {analyst.REASONS_TITLE}")
            for reason in answer.reasons:
                st.text(reason)
        if answer.suggestions:
            st.markdown("##### Suggestions")
            for suggestion in answer.suggestions:
                st.text(suggestion)
            st.page_link("screens/findings.py", label="Go to the Findings screen to approve or reject")


def show_examples(files):
    st.info("**The AI analyst is switched off**, so you cannot type a question here. "
            "Every other screen works without it.")
    if files.use_own:
        st.markdown("The example questions are about the fake café, not your files, so they are hidden. "
                    "To see them, choose **Fake café sample** on the Your data screen.")
        return
    st.warning(sample.FAKE_LABEL)
    n = st.radio("Example questions about the fake café", range(len(examples.EXAMPLES)),
                 format_func=lambda i: examples.EXAMPLES[i]["question"])
    answer = example_answer(n)
    st.markdown(f"**{examples.LABEL}** The figures, refusals and checks are real.")
    st.caption(examples.EXAMPLES[n]["about"])
    show(examples.EXAMPLES[n]["question"], answer)


def answer_safely(question, business, ai):
    try:
        return analyst.ask(question, business, ai)
    except Exception as error:  # an unexpected error's message could hold private details, so only its type is shown
        return analyst.Answer("failed", f"Something went wrong ({type(error).__name__}). Nothing was changed.")


def show_chat(files, key):
    try:
        ai = claude_api.connect(key)
    except analyst.AIError as error:
        st.error(f"**The AI analyst cannot start.** {error} Every other screen still works.")
        return
    if files.fake:
        st.warning(sample.FAKE_LABEL)

    mark = fingerprint(files)
    if st.session_state.get("business_mark") != mark:
        with st.spinner("Reading your files..."):
            st.session_state["business"] = analyst.load_business(files.sales, files.costs, files.others, files.vat)
        st.session_state["business_mark"] = mark
    business = st.session_state["business"]
    if business is None:
        st.info("sales.csv is needed, without a Stop message. Upload on the **Your data** screen.")
        return

    st.markdown(SENT)
    agreed = st.checkbox("I agree to send this. For a real business, its owner has agreed.",
                         value=st.session_state.get("agreed") == mark, key=f"agree-{mark}")
    st.session_state["agreed"] = mark if agreed else None
    history = st.session_state.setdefault("asked", {}).setdefault(mark, [])  # (question, answer), oldest first

    again = False
    if agreed:
        with st.container():
            question = st.chat_input("Ask about your sales, costs or problems", max_chars=analyst.LONGEST_QUESTION)
        if question:
            same = question.strip().casefold()
            found = next((n for n, (asked, answer) in enumerate(history)
                          if asked.strip().casefold() == same and answer.status != "failed"), None)
            if found is None:
                with st.spinner("Asking..."):
                    # Nothing from Streamlit between the paid call and saving it, so a click cannot lose it.
                    history.append((question, answer_safely(question, business, ai)))
                found = len(history) - 1
            else:
                again = True
            st.session_state["earlier"] = found

    if not history:
        return
    n = len(history) - 1
    if len(history) > 1:
        st.session_state.setdefault("earlier", n)
        n = st.selectbox("Your questions", range(len(history)), format_func=lambda i: history[i][0], key="earlier")
    if again:
        st.caption("You asked this already, so this is the saved answer. Nothing was sent again.")
    show(*history[n])


st.title("Ask AURELIA")
files = shared.chosen_files()
key = settings.ai_key() if settings.uploads_allowed() else None  # the public copy never uses a key
if key:
    show_chat(files, key)
else:
    show_examples(files)
