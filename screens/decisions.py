"""The "Decisions" screen: what the owner approved or rejected."""

import pandas as pd
import streamlit as st

from screens import shared

st.title("Decisions")
st.markdown("Every time you press Approve or Reject on the Findings screen, one line is added here.")
if shared.keeps_a_file():
    st.caption("Saved in decisions.csv on this computer. It is never sent to GitHub.")
else:
    st.caption("This is the public copy, so your decisions are forgotten when you leave.")

log = shared.read_log()
if not log:
    st.info("No decisions yet.")
    st.stop()

table = pd.DataFrame(log)[::-1]  # newest first
table["aed_per_month"] = [f"{float(v):,.0f}" if v.replace(".", "", 1).isdigit() else v
                          for v in table["aed_per_month"]]
table = table.drop(columns="key").rename(columns={
    "decided_at": "When (Dubai time)", "decision": "Decision", "title": "Finding",
    "aed_per_month": "AED a month", "sure": "How sure", "note": "Note", "data": "Data"})
st.dataframe(table, hide_index=True, width="stretch")
st.caption("If a finding appears twice, the newest line is your current decision. "
           "Approving means you agreed. AURELIA changed nothing in the business.")
