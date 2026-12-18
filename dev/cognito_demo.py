import sys
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent)
)

import streamlit as st

from backend import cognito_auth as auth


st.set_page_config(
    page_title="SafeCopy Authentication",
    page_icon="🔐",
    layout="wide"
)
# auth.sync_cognito_logout()
try:
    owner_id = auth.require_owner()

except PermissionError:
    auth.show_login_page()
    st.stop()


st.success("Login successful!")

st.title("Welcome to SafeCopy")

st.write("Email:", st.user.email)

st.write("Owner ID:", owner_id)

if st.button("Log out"):
    auth.clear_session()
    st.logout()