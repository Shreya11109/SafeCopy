import streamlit as st

from dashboard.dashboard import show_dashboard

st.set_page_config(
    page_title="SafeCopy Dashboard",
    page_icon="🛡️",
    layout="wide"
)

show_dashboard("USER-001")