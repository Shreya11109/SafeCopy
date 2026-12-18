"""Streamlit navigation smoke tests for the owner UI."""

import time
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
import streamlit as st

from PIL import Image
from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def authenticated_owner(monkeypatch):
    """Simulate an authenticated Cognito owner for UI tests."""

    from backend import cognito_auth

    owner_id = "USER-001"

    fake_user = SimpleNamespace(
        is_logged_in=True,
        email="owner@example.com",
        sub="001",
        to_dict=lambda: {
            "sub": "001",
            "email": "owner@example.com",
            "email_verified": True,
            "iss": cognito_auth.EXPECTED_ISSUER,
            "exp": int(time.time()) + 3600,
            "iat": int(time.time()),
            "token_use": "id"
        }
    )

    monkeypatch.setattr(st, "user", fake_user)

    monkeypatch.setattr(
        cognito_auth,
        "require_owner",
        lambda: owner_id
    )

    return owner_id


def signed_in_app():
    """Create a Streamlit application test session."""

    page = AppTest.from_file(str(APP))

    page.session_state["owner_id"] = "USER-001"
    page.session_state["owner_last_seen"] = time.time()

    return page


def test_quick_action_opens_upload_page(authenticated_owner):

    page = signed_in_app().run()

    assert not page.exception

    page.button(
        key="create_protected_copy"
    ).click().run()

    assert not page.exception

    assert any(
        "Choose a document to preview" in item.value
        for item in page.markdown
    )

    assert page.get("file_uploader")


def test_upload_flow_validates_file_and_advances_to_prepare(
    authenticated_owner
):

    buffer = BytesIO()

    Image.new(
        "RGB",
        (100, 70),
        "white"
    ).save(buffer, format="PNG")

    page = signed_in_app().run()

    page.button(
        key="create_protected_copy"
    ).click().run()

    page.file_uploader[0].set_value(
        (
            "fictional.png",
            buffer.getvalue(),
            "image/png"
        )
    ).run()

    page.text_input(
        key="upload_recipient"
    ).set_value("Asha Realty").run()

    page.button(
        key="validate_upload_continue"
    ).click().run()

    assert not page.exception

    assert (
        page.radio(key="navigation").value
        == "Prepare Document"
    )

    docs = page.session_state["docs"]

    assert len(docs) == 1

    assert docs[0]["filename"] == "fictional.png"


def test_private_recipient_link_uses_m3_page_without_owner_login(
    monkeypatch
):

    from backend import recipient

    def render(copy_id, token):

        st.markdown(f"Recipient page {copy_id}")

    monkeypatch.setattr(
        recipient,
        "show_recipient_page",
        render
    )

    page = AppTest.from_file(str(APP))

    page.query_params["copy_id"] = "COPY-123"
    page.query_params["token"] = "private-token"

    page.run()

    rendered = " ".join(
        item.value for item in page.markdown
    )

    assert not page.exception

    assert "Recipient page COPY-123" in rendered

    assert not page.radio


def test_document_row_opens_split_preparation_workspace(
    authenticated_owner
):

    image = Image.new(
        "RGB",
        (240, 160),
        "white"
    )

    buffer = BytesIO()

    image.save(buffer, format="PNG")

    page = signed_in_app()

    page.session_state["docs"] = [
        {
            "document_id": "DOC-UI-1",
            "filename": "fictional-id.png",
            "uploaded_at": "17 Dec 2026",
            "image_bytes": buffer.getvalue(),
            "original_bytes": buffer.getvalue(),
            "purpose": "PG_ENQUIRY",
            "selected_fields": [],
            "recipient": "Test recipient",
            "detections": [],
            "manual": [],
            "drafts": [],
        }
    ]

    page.run()

    assert not page.exception

    assert any(
        "fictional-id.png" in item.value
        for item in page.markdown
    )

    page.button(
        key="open_DOC-UI-1"
    ).click().run()

    assert not page.exception

    assert (
        page.radio(key="navigation").value
        == "Prepare Document"
    )

    assert any(
        "SOURCE PREVIEW" in item.value
        for item in page.markdown
    )


def test_review_requires_confirmation_before_approval(
    authenticated_owner
):

    buffer = BytesIO()

    Image.new(
        "RGB",
        (80, 60),
        "white"
    ).save(buffer, format="PNG")

    png = buffer.getvalue()

    page = signed_in_app()

    page.session_state["docs"] = [
        {
            "document_id": "DOC-UI-2",
            "filename": "fictional-review.png",
            "image_bytes": png,
            "purpose": "PG_ENQUIRY",
            "recipient": "Asha Realty",
            "drafts": [
                {
                    "copy_id": "COPY-UI-2",
                    "recipient": "Asha Realty",
                    "purpose": "PG_ENQUIRY",
                    "fields": ["dob"],
                    "manual": [],
                    "processed_png": png,
                    "confirmed_masked_fields": ["dob"],
                    "stats": None,
                    "approval": None,
                    "expiry_state": {},
                }
            ],
        }
    ]

    page.run()

    assert not page.exception

    page.radio(
        key="navigation"
    ).set_value("Review and Approve").run()

    assert not page.exception

    approve = page.button(
        key="approve_COPY-UI-2"
    )

    # Approval must remain disabled before confirmation.
    assert approve.disabled

    page.checkbox(
        key="confirm_review_COPY-UI-2"
    ).set_value(True).run()

    # Approval becomes available after confirmation.
    assert not page.button(
        key="approve_COPY-UI-2"
    ).disabled

    page.button(
        key="approve_COPY-UI-2"
    ).click().run()

    assert not page.exception

    assert any(
        "Approved · image and sharing terms confirmed" in item.value
        for item in page.success
    )


def test_owner_pages_render_without_ui_exceptions(
    monkeypatch,
    authenticated_owner
):

    from backend import database

    monkeypatch.setattr(
        database,
        "get_all_shares",
        lambda owner_id: []
    )

    page = signed_in_app().run()

    assert not page.exception

    for route, expected in (
        ("Prepare Document", "Prepare a protected copy"),
        ("Review and Approve", "Review the protected copy"),
        ("My Shared Documents", "My shared documents"),
        ("Owner Dashboard", "Owner dashboard"),
        ("Home / Workspace", "Your document workspace"),
    ):

        page.radio(
            key="navigation"
        ).set_value(route).run()

        assert not page.exception, route

        assert any(
            expected in item.value
            for item in page.markdown
        ), route