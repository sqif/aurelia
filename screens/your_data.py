"""The "Your data" screen: choose files, match columns, see what is missing."""

import pandas as pd
import streamlit as st

from aurelia import calculate, checks, load, overview, settings
from aurelia.sample import FAKE_LABEL, SAMPLES, fake_label

SHOW = {"Stop": st.error, "Warning": st.warning, "Note": st.info}


@st.cache_data
def read(data):
    return load.read_csv(data)


@st.cache_data
def check(kind, raw, mapping, day_first=None):
    return checks.CHECKS[kind](raw, mapping, day_first=day_first)


def match_columns(raw, kind, key):
    guess = load.guess_mapping(raw.columns, kind)
    required = load.COLUMNS[kind]["required"]
    unmatched = any(guess[c] is None for c in required)
    with st.expander("Match the column names", expanded=unmatched):
        options = [None, *raw.columns]
        return {
            name: st.selectbox(
                name if name in required else f"{name} (optional)",
                options,
                index=options.index(source),
                format_func=lambda c: "(not matched)" if c is None else str(c),
                key=f"{key}-{name}",
            )
            for name, source in guess.items()
        }


def handle_file(kind, data, key):
    """Read, match and check one file. Returns the check result, or None."""
    try:
        raw = read(data)
    except load.LoadError as error:
        st.error(f"**Stop.** {error}")
        return None

    mapping = match_columns(raw, kind, key)
    result = check(kind, raw, mapping)
    if result.needs_date_order:
        asked = st.empty()
        order = st.radio("**Which comes first in these dates?**", ["Day", "Month"], index=None,
                         horizontal=True, key=f"{key}-order")
        if not order:
            asked.warning("**AURELIA needs your answer below** before it can use this file. "
                          "03/04 could be 3 April or 4 March.", icon="👇")
        if order:
            result = check(kind, raw, mapping, day_first=order == "Day")

    for issue in result.issues:
        SHOW[issue.level](f"**{issue.level}.** {issue.message}")
    if len(result.rejected):
        with st.expander(f"Rows set aside ({len(result.rejected):,})"):
            st.dataframe(result.rejected.head(500), hide_index=True)
    if result.can_continue:
        st.success(f"{len(result.clean):,} rows ready to use.")
        with st.expander("First 5 rows"):
            st.dataframe(result.clean.head(), hide_index=True)
    return result


def has_problem(result):
    return result is not None and any(i.level != "Note" for i in result.issues)


def status(result):
    if result is None:
        return "No file"
    if result.needs_date_order:
        return "Answer needed (dates)"
    if not result.can_continue:
        return "Stopped"
    warnings = sum(i.level == "Warning" for i in result.issues)
    return f"{warnings} warning{'' if warnings == 1 else 's'}" if warnings else "Ready"


st.title("Your data")
label = st.empty()

use_own = False
own = {}
if settings.uploads_allowed():
    # Remember the choice and the checked files, so the other screens can use them.
    choices = ["Fake café sample", "My own files"]
    st.session_state.setdefault("which", choices[st.session_state.get("use_own", False)])
    use_own = st.radio("Which data?", choices, horizontal=True, key="which") == choices[1]
    st.session_state["use_own"] = use_own
    own = st.session_state.setdefault("own", {})
else:
    st.caption("Uploads are switched off on this copy. It shows the fake café only.")

question = st.empty()  # filled in if a file's dates can be read two ways
summary = st.empty()  # filled in once every file has been checked
results = {}
for kind, file_name in checks.FILE_NAMES.items():
    if use_own:
        before = own.get(kind)
    else:
        sample_data = (SAMPLES / file_name).read_bytes()
        raw = read(sample_data)
        before = check(kind, raw, load.guess_mapping(raw.columns, kind))
    just_uploaded = use_own and st.session_state.get(f"upload-{kind}") is not None
    with st.expander(file_name, expanded=has_problem(before) or just_uploaded):
        if not use_own:
            results[kind] = handle_file(kind, sample_data, f"{kind}-sample")
            continue
        upload = st.file_uploader(f"Upload {file_name}", type="csv", key=f"upload-{kind}")
        if upload is not None:
            results[kind] = own[kind] = handle_file(kind, upload.getvalue(), f"{kind}-{upload.file_id}")
        elif kind in own:
            results[kind] = own[kind]
            st.info(f"Using the {file_name} you uploaded earlier. Upload again to replace it.")
        else:
            st.info("No file yet.")

summary.table(pd.DataFrame(
    {"Status": [status(results.get(kind)) for kind in checks.FILE_NAMES],
     "Rows ready": [f"{len(r.clean):,}" if (r := results.get(kind)) and r.can_continue else overview.DASH
                    for kind in checks.FILE_NAMES]},
    index=pd.Index(list(checks.FILE_NAMES.values()), name="File")))

usable = {kind: r for kind, r in results.items() if r and r.can_continue}
sales, costs = usable.get("sales"), usable.get("item_costs")
asking = [checks.FILE_NAMES[kind] for kind, r in results.items() if r and r.needs_date_order]
if asking:
    question.warning(f"**One question for you about {', '.join(asking)}:** which comes first in its dates, "
                     "the day or the month? Answer it inside that file's box below.", icon="👇")
elif results.get("sales") and results["sales"].can_continue:
    st.page_link("screens/findings.py", label="**See the biggest problems →**")
fake = FAKE_LABEL if not use_own else fake_label(sales.clean) if sales else None
if fake:
    label.warning(fake)

st.subheader("The files together")
if sales and costs:
    issues, covered = checks.check_together(sales.clean, costs.clean)
    if "customers" in usable:
        issues += checks.check_members(sales.clean, usable["customers"].clean)
    for issue in issues:
        SHOW[issue.level](f"**{issue.level}.** {issue.message}")
    st.metric("Share of sales that have a cost", f"{covered:.1f}%")

    lines = calculate.line_figures(sales.clean, costs.clean)
    running = calculate.RunningCosts(lines, results.get("expenses"), results.get("inventory"),
                                     results.get("staff_shifts"))
    missing = running.missing(running.days[0], running.days[-1])
    if missing:
        st.warning("**Operating profit cannot be fully calculated.** Missing:\n\n"
                   + "\n".join(f"- {overview.gap(*item)}" for item in missing))
    else:
        st.success("Operating profit (after expenses, wages and wasted stock) can be calculated for every day.")
else:
    st.error("**Stop.** Both sales.csv and item_costs.csv are needed, without a Stop message, "
             "before profit can be worked out.")
