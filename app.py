"""Starts AURELIA.  Run with:  streamlit run app.py"""

import streamlit as st

st.set_page_config(page_title="AURELIA", layout="wide")
st.sidebar.title("AURELIA")
# The only CSS in the app: small grey text a shade darker, and a box round the biggest problem.
st.html("""<style>
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #66533F; opacity: 1; }
.st-key-top-finding { border: 2px solid #7A4A1E; border-left-width: 10px; }
</style>""")
st.navigation([
    st.Page("screens/your_data.py", title="Your data", default=True),
    st.Page("screens/overview.py", title="Overview"),
    st.Page("screens/findings.py", title="Findings"),
    st.Page("screens/decisions.py", title="Decisions"),
    st.Page("screens/ask.py", title="Ask AURELIA"),
]).run()
