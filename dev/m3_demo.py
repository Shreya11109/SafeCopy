"""Try M3 without waiting for M1, M2 or M4. Development only: do not deploy this file.

Pretend database (no AWS needed):  streamlit run dev/m3_demo.py
Real DynamoDB tables:              streamlit run dev/m3_demo.py -- --aws
"""
import io
import os
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
from PIL import Image, ImageDraw

import frontend.s3_storage as s3_storage
from backend import auth, database, sharing
from backend.access_control import get_share_status, to_utc_string, utc_now
from backend.recipient import show_recipient_page
from config import settings

USE_AWS = "--aws" in sys.argv


@st.cache_resource
def start_pretend_aws():
    from argon2 import PasswordHasher
    from moto import mock_aws

    from scripts.create_tables import create_tables

    os.environ.pop("AWS_PROFILE", None)
    mock = mock_aws()
    mock.start()
    database._dynamodb.cache_clear()
    create_tables()
    settings.OWNER_USERNAME = "riya"
    settings.OWNER_PASSWORD_HASH = PasswordHasher().hash("demo-pass")
    return mock


def sample_png(s3_key):
    """Stands in for M1's get_from_s3."""
    image = Image.new("RGB", (640, 360), "#eef2f7")
    draw = ImageDraw.Draw(image)
    draw.text((30, 30), "FICTIONAL SAMPLE ID\nName: Riya Example", fill="black", font_size=26)
    draw.rectangle((30, 120, 420, 160), fill="black")
    draw.rectangle((30, 180, 420, 220), fill="black")
    draw.text((30, 310), s3_key.split("/")[-1], fill="#b00020", font_size=18)
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


if not USE_AWS:
    start_pretend_aws()
s3_storage.get_from_s3 = sample_png

# This is the same routing M1 needs in app.py.
if "copy_id" in st.query_params:
    show_recipient_page(st.query_params["copy_id"], st.query_params.get("token", ""))
    st.stop()

try:
    owner_id = auth.require_owner()
except PermissionError:
    auth.show_login_page()
    if not USE_AWS:
        st.info("Pretend mode login: riya / demo-pass")
    st.stop()

st.sidebar.button("Log out", on_click=auth.logout)
st.title("M3 test page")
st.caption("Real DynamoDB" if USE_AWS else "Pretend database. Everything resets when you stop the app.")

with st.form("new_share"):
    recipient = st.text_input("Recipient", "Asha Realty")
    minutes = st.number_input("Expires in (minutes)", 1, 1440, 15)
    views = st.number_input("Maximum views", 1, 50, 5)
    if st.form_submit_button("Create share"):
        copy_id = sharing.generate_copy_id()
        st.session_state["last_link"] = recipient, sharing.create_share({
            "document_id": "DOC-1001",
            "copy_id": copy_id,
            "recipient_name": recipient,
            "purpose": "PG enquiry",
            "s3_key": f"protected/{owner_id}/{copy_id}.png",
            "masked_fields": ["dob", "address"],
            "expires_at": to_utc_string(utc_now() + timedelta(minutes=int(minutes))),
            "max_views": int(views),
        })
if "last_link" in st.session_state:
    name, link = st.session_state["last_link"]
    st.write(f"Link for {name}. Open it in a private/incognito window:")
    st.code(link, language=None)

st.subheader("Shares")
st.button("Refresh")
for share in database.get_all_shares(owner_id):
    copy_id = share["copy_id"]
    status = get_share_status(share, utc_now())
    with st.expander(f"{share['recipient_name']} | {status} | {share['view_count']}/{share['max_views']} views"):
        if st.button("Revoke", key=copy_id, disabled=status != "ACTIVE"):
            sharing.revoke_share(owner_id, copy_id)
            st.rerun()
        st.dataframe(database.get_access_logs(owner_id, copy_id))
