"""What more than one screen needs: which data to show, and where decisions are kept."""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from aurelia import calculate, checks, decisions, sample, settings


@dataclass
class Chosen:
    lines: pd.DataFrame
    costs: pd.DataFrame | None  # None when there is no usable cost file
    label: str
    others: dict  # the step 6 files: check results by kind, None when not given
    running: calculate.RunningCosts

    def table(self, kind):
        """The checked rows of one step 6 file, or None when it cannot be used."""
        result = self.others.get(kind)
        return result.clean if result and result.can_continue else None


@st.cache_data
def sample_results():
    return sample.load_sample(), sample.load_others()


@dataclass
class Files:
    """The checked files a screen should use, before anything is calculated."""

    sales: object  # check results, None when not given
    costs: object
    others: dict
    use_own: bool
    fake: str | None  # the FAKE DATA label, or None for real files
    vat: float


def chosen_files():
    """The fake café, or the owner's files. The public copy only ever shows the fake café."""
    use_own = settings.uploads_allowed() and st.session_state.get("use_own", False)
    if use_own:
        own = st.session_state.get("own", {})
        sales, costs = own.get("sales"), own.get("item_costs")
        others = {kind: own.get(kind) for kind in sample.OTHER_KINDS}
    else:
        (sales, costs), others = sample_results()

    fake = sample.FAKE_LABEL
    if use_own:
        fake = sample.fake_label(sales.clean) if sales and sales.can_continue else None
    vat = calculate.DEFAULT_VAT_PERCENT if fake else settings.vat_percent()
    return Files(sales, costs, others, use_own, fake, vat)


def choose_data(needs_costs):
    """The sales to show, with the labels and warnings that go with them. Stops if there are none."""
    files = chosen_files()
    sales, costs, others = files.sales, files.costs, files.others
    use_own, fake, vat = files.use_own, files.fake, files.vat
    if fake:
        st.warning(fake)

    has_sales = bool(sales and sales.can_continue)
    has_costs = bool(costs and costs.can_continue)
    if not has_sales or (needs_costs and not has_costs):
        needed = "Both sales.csv and item_costs.csv are" if needs_costs else "sales.csv is"
        st.info(f"{needed} needed, without a Stop message. Upload on the **Your data** screen.")
        st.stop()

    try:
        lines = calculate.line_figures(sales.clean, costs.clean if has_costs else None, vat)
    except ValueError as error:
        st.error(f"**Stop.** {error} Check vat_percent in local_settings.toml.")
        st.stop()

    issues = checks.all_issues(sales, costs, others)
    warnings = [i for i in issues if i.level == "Warning"]
    if warnings:
        st.warning("**Missing or incomplete data** (about the whole files)\n\n"
                   + "\n".join(f"- {i.message}" for i in warnings))
    running = calculate.RunningCosts(lines, others.get("expenses"), others.get("inventory"),
                                     others.get("staff_shifts"))
    label = {None: "My own files", sample.FAKE_LABEL: "Fake café"}.get(fake, "Fake flower shop")
    return Chosen(lines, costs.clean if has_costs else None, label, others, running)


def keeps_a_file():
    """Only the owner's laptop keeps decisions. The public site forgets them."""
    return settings.uploads_allowed()


def read_log():
    """Every decision, oldest first."""
    if not keeps_a_file():
        return st.session_state.get("decisions", [])
    try:
        return decisions.load()
    except (OSError, ValueError) as error:
        st.error(f"The decision log could not be read, so earlier decisions are not shown. ({error})")
        return []


def add_to_log(line):
    """Save one decision. This is the only thing Approve and Reject do. Returns True if it was saved."""
    if not keeps_a_file():
        st.session_state.setdefault("decisions", []).append(line)
        return True
    try:
        decisions.save(line)
        return True
    except OSError:
        return False
