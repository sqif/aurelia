"""Starts AURELIA.  Run with:  streamlit run app.py"""

import streamlit as st

st.set_page_config(page_title="AURELIA", layout="wide")
st.sidebar.title("AURELIA")
st.navigation([
    st.Page("screens/your_data.py", title="Your data", default=True),
    st.Page("screens/overview.py", title="Overview"),
]).run()
