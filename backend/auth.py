"""Owner login, logout and session timeout."""
import hmac
import time

import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from config import settings

SESSION_TIMEOUT_SECONDS = 30 * 60  # idle time before the owner must log in again
_hasher = PasswordHasher()  # Argon2id by default


def login(username, password):
    """Start an owner session. Returns True on success."""
    if not settings.OWNER_PASSWORD_HASH:
        raise RuntimeError("OWNER_PASSWORD_HASH is not set. Run scripts/hash_password.py.")
    try:
        password_ok = _hasher.verify(settings.OWNER_PASSWORD_HASH, password)
    except VerificationError:
        password_ok = False
    except InvalidHashError as exc:
        raise RuntimeError("OWNER_PASSWORD_HASH is not a valid Argon2 hash.") from exc
    name_ok = hmac.compare_digest(username.encode(), settings.OWNER_USERNAME.encode())
    if not (password_ok and name_ok):
        return False
    st.session_state["owner_id"] = settings.OWNER_ID
    st.session_state["owner_last_seen"] = time.time()
    return True


def logout():
    """End the session and drop everything the owner had open, including document bytes."""
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def require_owner():
    """Return the logged-in owner ID, or raise PermissionError."""
    owner_id = st.session_state.get("owner_id")
    if not owner_id:
        raise PermissionError("Please log in.")
    if time.time() - st.session_state.get("owner_last_seen", 0) > SESSION_TIMEOUT_SECONDS:
        logout()
        raise PermissionError("Your session timed out. Please log in again.")
    st.session_state["owner_last_seen"] = time.time()
    return owner_id


def verify_owner(owner_id):
    """Check that a supplied owner ID is the one actually logged in."""
    if require_owner() != owner_id:
        raise PermissionError("This does not belong to the logged-in owner.")
    return owner_id


def show_login_page():
    """Render the existing M3 login form with SafeCopy's shared presentation."""
    from frontend.theme import apply_theme
    apply_theme()

    left, center, right = st.columns([1, 1.35, 1], gap="large")
    with center:
        with st.container(border=True, key="safecopy-login-card"):
            st.markdown(
                "<div style='text-align:center;padding:.35rem 0 .65rem'>"
                "<div style='font-size:2rem;font-weight:800;letter-spacing:-.04em'>🔒 SafeCopy</div>"
                "<div style='color:#9eada3;margin:.45rem 0 1.2rem'>Private document workspace</div>"
                "</div>",
                unsafe_allow_html=True,
            )
            st.header("Sign in to your workspace")
            st.caption("Use your owner account to manage protected document copies.")
            with st.form("login_form"):
                username = st.text_input("Username", placeholder="Enter your username")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button(
                    "Log in securely", type="primary", use_container_width=True
                )
            if submitted:
                if login(username, password):
                    st.rerun()
                st.error("Wrong username or password.")
