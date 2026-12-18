"""M3 tests. They use a pretend AWS, so no account is needed:  python -m pytest"""
import threading
from datetime import timedelta
from urllib.parse import parse_qs, urlparse
import time
from types import SimpleNamespace
from backend import cognito_auth

import pytest
import streamlit as st
from argon2 import PasswordHasher
from botocore.exceptions import ClientError, EndpointConnectionError
from moto import mock_aws
from streamlit.testing.v1 import AppTest

from backend import access_control, auth, database, sharing
from backend.access_control import get_share_status, new_request, to_utc_string, utc_now
from config import settings
from scripts.create_tables import create_tables

OWNER = "USER-001"
PNG = b"approved png"
def mock_cognito_user(monkeypatch, sub="001"):

    claims = {
        "sub": sub,
        "email": f"user{sub}@example.com",
        "email_verified": True,
        "iss": cognito_auth.EXPECTED_ISSUER,
        "aud": "test-client-id",
        "exp": int(time.time()) + 3600,
    }

    user = SimpleNamespace(
        is_logged_in=True,
        email=claims["email"],
        to_dict=lambda: claims.copy()
    )

    monkeypatch.setattr(st, "user", user)

    monkeypatch.setattr(
        st,
        "secrets",
        {"auth": {"client_id": "test-client-id"}}
    )

    def fake_logout():
        user.is_logged_in = False

    monkeypatch.setattr(st, "logout", fake_logout)

    return user


@pytest.fixture(autouse=True)
def app(monkeypatch):
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setattr(st, "session_state", {})
    monkeypatch.setattr(settings, "OWNER_ID", OWNER)
    monkeypatch.setattr(settings, "OWNER_USERNAME", "riya")
    monkeypatch.setattr(settings, "OWNER_PASSWORD_HASH", PasswordHasher().hash("correct horse"))
    with mock_aws():
        database._dynamodb.cache_clear()
        create_tables()
        assert auth.login("riya", "correct horse")

        mock_cognito_user(monkeypatch)

        yield
        
    database._dynamodb.cache_clear()


def share_data(**changes):
    copy_id = sharing.generate_copy_id()
    data = {
        "document_id": "DOC-101",
        "copy_id": copy_id,
        "recipient_name": "Asha Realty",
        "purpose": "PG Verification",
        "s3_key": f"protected/{OWNER}/{copy_id}.png",
        "masked_fields": ["dob", "phone"],
        "expires_at": to_utc_string(utc_now() + timedelta(minutes=15)),
        "max_views": 5,
    }
    return {**data, **changes}


def make_share(**changes):
    query = parse_qs(urlparse(sharing.create_share(share_data(**changes))).query)
    return query["copy_id"][0], query["token"][0]


def click(copy_id, token, request=None, fetch=lambda key: PNG):
    return access_control.reveal(copy_id, token, request or new_request(), fetch)


def event_types(copy_id):
    return [e["event_type"] for e in database.get_access_logs(OWNER, copy_id)]


def views(copy_id):
    return database.get_share_internal(copy_id)["view_count"]


# Login

def test_wrong_login_is_refused():
    auth.logout()
    assert not auth.login("riya", "wrong")
    assert not auth.login("someone", "correct horse")
    with pytest.raises(PermissionError):
        auth.require_owner()


def test_session_times_out():
    st.session_state["owner_last_seen"] -= auth.SESSION_TIMEOUT_SECONDS + 1
    with pytest.raises(PermissionError):
        auth.require_owner()


def test_logged_out_owner_can_do_nothing():
    copy_id, _ = make_share()
    cognito_auth.logout()

    for call in (
        lambda: database.get_all_shares(OWNER),
        lambda: database.get_access_logs(OWNER, copy_id),
        lambda: sharing.create_share(share_data()),
        lambda: sharing.revoke_all(OWNER),
    ):
        with pytest.raises(PermissionError):
            call()

    assert sharing.revoke_share(OWNER, copy_id) is False

    assert database.get_share_internal(copy_id)["revoked"] is False

def test_other_owner_is_refused(monkeypatch):

    copy_id, _ = make_share()

    mock_cognito_user(monkeypatch, sub="002")

    assert cognito_auth.require_owner() == "USER-002"

    assert sharing.revoke_share(OWNER, copy_id) is False

    assert sharing.revoke_share(
        "USER-002", copy_id
    ) is False

    with pytest.raises(PermissionError):
        database.get_access_logs("USER-002", copy_id)

    with pytest.raises(PermissionError):
        database.get_all_shares(OWNER)

    assert database.get_all_shares("USER-002") == []

    assert database.get_share_internal(
        copy_id
    )["revoked"] is False

# Creating shares

@pytest.mark.parametrize("bad", [
    {"max_views": 0}, {"max_views": True}, {"max_views": "5"},
    {"expires_at": "2020-01-01T00:00:00Z"}, {"expires_at": "tomorrow"},
    {"s3_key": "protected/USER-002/x.png"}, {"recipient_name": " "},
    {"masked_fields": ["my real phone number"]},
])
def test_bad_share_data_is_refused(bad):
    with pytest.raises(ValueError):
        sharing.create_share(share_data(**bad))
    assert database.get_all_shares(OWNER) == []


def test_copy_id_cannot_be_reused():
    data = share_data()
    sharing.create_share(data)
    with pytest.raises(ValueError):
        sharing.create_share(data)


def test_token_is_not_stored_or_returned():
    copy_id, token = make_share()
    assert token not in str(database.get_share_internal(copy_id))
    share = database.get_all_shares(OWNER)[0]
    assert "token_hash" not in share
    assert type(share["view_count"]) is int
    click(copy_id, token)
    assert set(database.get_access_logs(OWNER, copy_id)[0]) == {
        "event_id", "copy_id", "timestamp", "event_type"}


def test_failed_saves_are_reported_correctly(monkeypatch):
    offline = EndpointConnectionError(endpoint_url="x")
    real_insert = database.insert_share

    def saved_but_reply_lost(item):
        real_insert(item)
        raise offline

    def not_saved(item):
        raise offline

    monkeypatch.setattr(database, "insert_share", saved_but_reply_lost)
    copy_id, token = make_share()
    assert click(copy_id, token)[0] == "SUCCESS"

    monkeypatch.setattr(database, "insert_share", not_saved)
    with pytest.raises(sharing.ShareNotSaved):
        make_share()
    monkeypatch.setattr(database, "get_share_internal", not_saved)
    with pytest.raises(sharing.ShareStateUnknown):
        make_share()


# Status

def test_status_order_and_exact_expiry():
    share = {"revoked": False, "expires_at": "2026-12-18T10:00:00Z", "view_count": 0, "max_views": 1}
    assert get_share_status(share, "2026-12-18T09:59:59Z") == "ACTIVE"
    assert get_share_status(share, "2026-12-18T10:00:00Z") == "EXPIRED"
    share["view_count"] = 1
    assert get_share_status(share, "2026-12-18T09:59:59Z") == "LIMIT_REACHED"
    assert get_share_status(share, "2026-12-18T10:00:00Z") == "EXPIRED"
    share["revoked"] = True
    assert get_share_status(share, "2026-12-18T10:00:00Z") == "REVOKED"


# Reveals

def test_wrong_token_never_touches_storage():
    copy_id, _ = make_share()
    other_id, other_token = make_share()

    def must_not_run(key):
        raise AssertionError("storage was read")

    for token in ("", "guess", other_token, None):
        assert click(copy_id, token, fetch=must_not_run) == ("INVALID", None)
    assert click("COPY-missing", "guess", fetch=must_not_run) == ("INVALID", None)
    assert views(copy_id) == 0 and event_types(copy_id) == []


def test_last_view_works_and_next_is_denied():
    copy_id, token = make_share(max_views=2)
    results = [click(copy_id, token) for _ in range(3)]
    assert results == [("SUCCESS", PNG), ("SUCCESS", PNG), ("LIMIT_REACHED", None)]
    assert views(copy_id) == 2
    assert sorted(event_types(copy_id)) == ["LIMIT_REACHED", "VIEW_SUCCESS", "VIEW_SUCCESS"]


def test_expired_link_is_denied(monkeypatch):
    copy_id, token = make_share()
    later = utc_now() + timedelta(minutes=16)
    monkeypatch.setattr(access_control, "utc_now", lambda: later)
    assert click(copy_id, token) == ("EXPIRED", None)
    assert views(copy_id) == 0 and event_types(copy_id) == ["ACCESS_EXPIRED"]


def test_same_click_counts_once_even_on_the_last_view():
    copy_id, token = make_share(max_views=1)
    request = new_request()
    assert click(copy_id, token, request) == ("SUCCESS", PNG)
    assert click(copy_id, token, request) == ("SUCCESS", PNG)
    assert views(copy_id) == 1 and event_types(copy_id) == ["VIEW_SUCCESS"]
    sharing.revoke_share(OWNER, copy_id)
    assert click(copy_id, token, request) == ("REVOKED", None)


def test_storage_failure_costs_no_view():
    copy_id, token = make_share()

    def broken(key):
        raise RuntimeError("S3 is down")

    assert click(copy_id, token, fetch=broken) == ("ERROR", None)
    assert views(copy_id) == 0 and event_types(copy_id) == ["ERROR"]


def test_two_requests_for_one_view():
    """Both requests pass the first check, then race for the last view."""
    copy_id, token = make_share(max_views=1)
    both_checked = threading.Barrier(2, timeout=10)
    results = []

    def fetch(key):
        both_checked.wait()
        return PNG

    threads = [threading.Thread(target=lambda: results.append(click(copy_id, token, fetch=fetch)))
               for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(r[0] for r in results) == ["LIMIT_REACHED", "SUCCESS"]
    assert views(copy_id) == 1


def test_revoke_during_a_reveal_wins():
    copy_id, token = make_share()

    def revoke_then_return(key):
        sharing.revoke_share(OWNER, copy_id)
        return PNG

    assert click(copy_id, token, fetch=revoke_then_return) == ("REVOKED", None)
    assert views(copy_id) == 0


def test_busy_share_is_retried(monkeypatch):
    copy_id, token = make_share()
    client = database._dynamodb().meta.client
    real, calls = client.transact_write_items, []

    def busy_once(**kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise ClientError({"Error": {"Code": "TransactionCanceledException", "Message": ""},
                               "CancellationReasons": [{"Code": "TransactionConflict"}, {"Code": "None"}]},
                              "TransactWriteItems")
        return real(**kwargs)

    monkeypatch.setattr(client, "transact_write_items", busy_once)
    assert click(copy_id, token) == ("SUCCESS", PNG)
    assert len(calls) == 2 and views(copy_id) == 1


# Revoking

def test_revoking_asha_leaves_sharma_working():
    asha, asha_token = make_share()
    sharma, sharma_token = make_share(recipient_name="Sharma Homes")
    assert click(asha, asha_token)[0] == "SUCCESS"
    assert sharing.revoke_share(OWNER, asha) is True
    assert sharing.revoke_share(OWNER, asha) is True
    assert click(asha, asha_token) == ("REVOKED", None)
    assert click(sharma, sharma_token) == ("SUCCESS", PNG)
    assert event_types(asha).count("SHARE_REVOKED") == 1
    assert sharing.revoke_share(OWNER, "COPY-missing") is False


def test_revoke_all_reports_failures(monkeypatch):
    good, _ = make_share()
    bad, _ = make_share()
    real = sharing.revoke_share
    monkeypatch.setattr(sharing, "revoke_share", lambda o, c: c != bad and real(o, c))
    assert sharing.revoke_all(OWNER) == {"revoked": [good], "failed": [bad]}


# Recipient page

def recipient_page(copy_id, token):
    import io
    from backend.recipient import show_recipient_page
    show_recipient_page(copy_id, token)


def test_page_counts_only_button_clicks(monkeypatch):
    copy_id, token = make_share(max_views=1)
    monkeypatch.undo()  # give the page Streamlit's real session_state
    import io
    from PIL import Image
    import frontend.s3_storage as storage
    out = io.BytesIO()
    Image.new("RGB", (4, 4)).save(out, "PNG")
    monkeypatch.setattr(storage, "get_from_s3", lambda key: out.getvalue())

    page = AppTest.from_function(recipient_page, args=(copy_id, token)).run()
    page.run()
    assert not page.exception and views(copy_id) == 0
    page.button[0].click().run()
    assert not page.exception and not page.error and views(copy_id) == 1
    page.run()
    assert views(copy_id) == 1 and "no views left" in page.warning[0].value
    page.button[0].click().run()
    assert views(copy_id) == 1
    bad = AppTest.from_function(recipient_page, args=(copy_id, "wrong")).run()
    assert "not valid" in bad.error[0].value and not bad.button


def test_unauthenticated_app_renders_only_login(monkeypatch):

    monkeypatch.undo()

    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    page = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py")
    )

    page.user["is_logged_in"] = False

    page.run()

    assert not page.exception

    assert any(
        "SafeCopy" in element.value
        for element in page.title
    )

    assert any(
        "Sign in or Create Account" in button.label
        for button in page.button
    )

    assert not page.radio
    assert not page.metric

def test_successful_login_and_logout():
    assert auth.login("riya", "correct horse") is True
    assert auth.require_owner() == OWNER
    auth.logout()
    with pytest.raises(PermissionError):
        auth.require_owner()


def test_authenticated_app_renders_owner_workspace(monkeypatch):

    monkeypatch.undo()

    import time
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    page = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py")
    )

    page.secrets["auth"] = {
        "client_id": "test-client-id"
    }

    page.user.update({
        "is_logged_in": True,
        "sub": "001",
        "email": "test@example.com",
        "email_verified": True,
        "iss": cognito_auth.EXPECTED_ISSUER,
        "aud": "test-client-id",
        "exp": int(time.time()) + 3600
    })

    page.run()

    assert not page.exception

    rendered = " ".join(
        element.value for element in page.markdown
    )

    assert "Your document workspace" in rendered

    assert any(
        element.label == "Navigation"
        for element in page.radio
    )

    assert page.session_state["owner_id"] == OWNER
   # ==========================================
# Amazon Cognito Security Tests
# ==========================================

@pytest.mark.parametrize("field,value", [
    ("email_verified", False),
    ("iss", "https://invalid-provider.example"),
    ("aud", "wrong-client-id"),
    ("sub", ""),
    ("exp", 0),
])
def test_invalid_cognito_identity_is_refused(
    monkeypatch, field, value
):
    user = mock_cognito_user(monkeypatch)

    claims = user.to_dict()
    claims[field] = value

    user.to_dict = lambda: claims.copy()

    with pytest.raises(PermissionError):
        cognito_auth.require_owner()


def test_cognito_session_timeout(monkeypatch):

    mock_cognito_user(monkeypatch)

    assert cognito_auth.require_owner() == OWNER

    st.session_state["owner_last_seen"] = (
        time.time()
        - cognito_auth.SESSION_TIMEOUT_SECONDS
        - 1
    )

    with pytest.raises(PermissionError):
        cognito_auth.require_owner()

    assert "owner_id" not in st.session_state


def test_cognito_account_switch_clears_documents(monkeypatch):

    mock_cognito_user(monkeypatch, sub="001")

    assert cognito_auth.require_owner() == "USER-001"

    st.session_state["docs"] = ["private-document"]
    st.session_state["copies"] = ["private-copy"]

    mock_cognito_user(monkeypatch, sub="002")

    assert cognito_auth.require_owner() == "USER-002"

    assert "docs" not in st.session_state
    assert "copies" not in st.session_state


def test_cognito_logout_clears_private_data(monkeypatch):

    mock_cognito_user(monkeypatch)

    assert cognito_auth.require_owner() == OWNER

    st.session_state["docs"] = ["private-document"]
    st.session_state["copies"] = ["private-copy"]

    cognito_auth.logout()

    assert "owner_id" not in st.session_state
    assert "docs" not in st.session_state
    assert "copies" not in st.session_state

    with pytest.raises(PermissionError):
        cognito_auth.require_owner() 