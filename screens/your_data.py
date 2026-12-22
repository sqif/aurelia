"""The "Your data" screen: choose files, match columns, see what is missing."""

from pathlib import Path

import streamlit as st

from aurelia import checks, load, settings

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"
FAKE_LABEL = "**FAKE DATA:** Creekside Coffee does not exist. Every figure is invented."
SHOW = {"Stop": st.error, "Warning": st.warning, "Note": st.info}
LATER_FILES = "expenses.csv, inventory.csv, customers.csv and staff_shifts.csv"


@st.cache_data
def sample_keys():
    """Receipt and time pairs in the fake cafe, to recognise copies of it."""
    table = load.read_csv((SAMPLES / "sales.csv").read_bytes())
    return set(zip(table["receipt_id"], table["sold_at"].str[:10]))


def looks_fake(clean):
    pairs = set(zip(clean["receipt_id"], clean["sold_at"].dt.strftime("%Y-%m-%d")))
    return len(pairs & sample_keys()) > len(pairs) / 2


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
        raw = load.read_csv(data)
    except load.LoadError as error:
        st.error(f"**Stop.** {error}")
        return None

    mapping = match_columns(raw, kind, key)
    check = checks.check_sales if kind == "sales" else checks.check_item_costs
    result = check(raw, mapping)
    if result.needs_date_order:
        order = st.radio("Which comes first in these dates?", ["Day", "Month"], index=None,
                         horizontal=True, key=f"{key}-order")
        if order:
            result = check(raw, mapping, day_first=order == "Day")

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


st.title("Your data")
label = st.empty()

use_own = False
if settings.uploads_allowed():
    use_own = st.radio("Which data?", ["Fake café sample", "My own files"], horizontal=True) == "My own files"
else:
    st.caption("Uploads are switched off on this copy. It shows the fake café only.")

results = {}
for kind, file_name in checks.FILE_NAMES.items():
    st.subheader(file_name)
    if use_own:
        upload = st.file_uploader(f"Upload {file_name}", type="csv", key=f"upload-{kind}")
        if upload is None:
            st.info("No file yet.")
            continue
        results[kind] = handle_file(kind, upload.getvalue(), f"{kind}-{upload.file_id}")
    else:
        results[kind] = handle_file(kind, (SAMPLES / file_name).read_bytes(), f"{kind}-sample")

sales = results.get("sales")
costs = results.get("item_costs")
if not use_own or (sales and sales.can_continue and looks_fake(sales.clean)):
    label.warning(FAKE_LABEL)

st.subheader("Both files together")
if sales and costs and sales.can_continue and costs.can_continue:
    issues, covered = checks.check_together(sales.clean, costs.clean)
    for issue in issues:
        SHOW[issue.level](f"**{issue.level}.** {issue.message}")
    st.metric("Share of sales that have a cost", f"{covered:.1f}%")
else:
    st.error("**Stop.** Both sales.csv and item_costs.csv are needed, without a Stop message, "
             "before profit can be worked out.")
st.info(f"**Note.** Not used yet: {LATER_FILES}. They are added in a later step, so rent, wages "
        "and other expenses are not counted.")
