"""The "Findings" screen: ranked problems with their evidence. It does no maths of its own."""

import pandas as pd
import streamlit as st

from aurelia import charts, decisions, findings, overview
from screens import shared


@st.cache_data(show_spinner="Checking the data...")
def results_for(lines, costs, expenses, inventory, shifts, customers):
    return findings.run_checks(lines, costs, expenses, inventory, shifts, customers)


def decide(finding, decision, data):
    """Runs when Approve or Reject is clicked. It only adds one line to the log."""
    note = f"note-{finding.key}"
    line = decisions.entry(finding, decision, st.session_state.get(note, ""), data)
    if shared.add_to_log(line):
        st.session_state[note] = ""
        st.session_state.pop("not_saved", None)
    else:
        st.session_state["not_saved"] = finding.title


def bullets(items):
    st.markdown("\n".join(f"- {item}" for item in items))


def show_details(finding, data, decided):
    st.markdown("##### Evidence")
    st.caption(f"{finding.evidence.chart.axis}. The darker bars are the ones this finding is about.")
    st.plotly_chart(charts.evidence(finding.evidence.chart), theme=None, config={"displayModeBar": False},
                    key=f"chart-{finding.key}")
    table = finding.evidence.table.copy()
    for column in table:
        if pd.api.types.is_numeric_dtype(table[column]):
            table[column] = [overview.number(v, column) for v in table[column]]
    st.table(table)
    files = " and ".join(f"{name} ({rows:,} {'row' if rows == 1 else 'rows'})"
                         for name, rows in finding.evidence.sources)
    st.caption(f"From {files}. Dates: {finding.evidence.period}.")

    st.markdown("##### How the money is worked out")
    st.markdown(finding.money.formula)
    st.markdown("##### How sure we are")
    st.markdown(f"**{finding.sure.capitalize()}.** {finding.sure_why}")
    st.markdown("##### Possible reasons, not proven")
    bullets(finding.reasons)
    st.markdown("##### Other explanations")
    bullets(finding.others)
    st.markdown("##### What to check first")
    bullets(finding.check_first)
    st.markdown("##### Suggested action")
    st.markdown(finding.action)

    st.text_input("Note (optional)", key=f"note-{finding.key}", max_chars=300)
    approve, reject, _ = st.columns([1, 1, 3])
    approve.button("Approve", key=f"approve-{finding.key}", type="primary", width="stretch",
                   on_click=decide, args=(finding, "Approved", data))
    reject.button("Reject", key=f"reject-{finding.key}", width="stretch",
                  on_click=decide, args=(finding, "Rejected", data))
    st.caption("This only saves your decision. It changes nothing in the business.")
    saved = st.empty()
    if decided:
        saved.markdown(f"Saved: **{decided['decision']}**. See the Decisions screen.")


st.title("Findings")
chosen = shared.choose_data(needs_costs=False)
results = results_for(chosen.lines, chosen.costs, *(chosen.table(kind) for kind in
                      ("expenses", "inventory", "staff_shifts", "customers")))
ranked = findings.ranked(results)
log = shared.read_log()
if "not_saved" in st.session_state:
    st.error(f"Your decision about \"{st.session_state['not_saved']}\" was **not saved**. "
             "If decisions.csv is open in Excel, close it and try again.")

if ranked:
    st.markdown("Biggest problems first. Less certain ones are moved down.")
    st.caption("Amounts found in sales are gross profit, before rent, wages and other expenses. Amounts found "
               "in costs are money spent. Two findings can be about the same money, so do not add them up.")
else:
    st.info("No problems to show. The table below says what was checked.")

for place, finding in enumerate(ranked, start=1):
    with st.container(border=True, key="top-finding" if place == 1 else None):
        if place == 1:
            st.badge("Start here: the biggest problem", color="primary")
        title, money = st.columns([3, 2])
        title.markdown(f"#### {place}. {finding.title}")
        about = "about " if finding.money.estimate else ""
        money.markdown(f"##### {about}AED {finding.money.aed_per_month:,.0f} a month")
        title.markdown(f"How sure we are: **{finding.sure}**")
        money.caption(f"{finding.money.kind}, {'an estimate' if finding.money.estimate else 'calculated'}")
        st.markdown(finding.saw)
        decided = decisions.latest(log, finding.key, chosen.label)
        banner = st.empty()  # always there, so the details below stay open after a click
        if decided:
            banner.success(f"**{decided['decision']}** on {decided['decided_at']}. You can still change your mind.")
        with st.expander("Evidence, reasons and what to check"):
            show_details(finding, chosen.label, decided)

st.subheader("What AURELIA checked")
st.table(pd.DataFrame({"Check": [r.name for r in results], "Result": [r.status for r in results]},
                      index=pd.Index([r.number for r in results], name="No.")))
notes = [f"Check {r.number}: {note}" for r in results for note in r.notes]
if notes:
    with st.expander("What these checks cannot see"):
        bullets(notes)
