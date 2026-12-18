"""Amazon Cognito authentication for SafeCopy."""

import time
import streamlit as st

SESSION_TIMEOUT_SECONDS = 30 * 60

EXPECTED_ISSUER = (
    "https://cognito-idp.ap-southeast-2.amazonaws.com/"
    "ap-southeast-2_6lItTguVk"
)
def sync_cognito_logout():
    """Complete Cognito logout after Streamlit logout."""

    if st.user.is_logged_in:
        st.html(
            """
            <script>
                sessionStorage.setItem(
                    "safecopy_logged_in", "true"
                );
            </script>
            """,
            unsafe_allow_javascript=True
        )

    else:
        st.html(
            """
            <script>
                if (
                    sessionStorage.getItem(
                        "safecopy_logged_in"
                    ) === "true"
                ) {
                    sessionStorage.removeItem(
                        "safecopy_logged_in"
                    );

                    window.location.replace(
                        "https://safecopy-auth-2026-6littguvk.auth.ap-southeast-2.amazoncognito.com/logout?client_id=7id1lkdeb2ob15favc3rj54bq7&logout_uri=http%3A%2F%2Flocalhost%3A8501%2F"
                    );
                }
            </script>
            """,
            unsafe_allow_javascript=True
        )


def clear_session():
    """Remove private workspace data from the current session."""

    for key in list(st.session_state.keys()):
        del st.session_state[key]


def logout():
    """Clear the workspace and sign out of Streamlit."""

    clear_session()

    if st.user.is_logged_in:
        st.logout()


def require_owner():
    """Return the authenticated Cognito owner's unique ID."""

    if not st.user.is_logged_in:
        clear_session()
        raise PermissionError("Please log in.")

    user = st.user.to_dict()

    if user.get("iss") != EXPECTED_ISSUER:
        clear_session()
        raise PermissionError("Invalid identity provider.")

    if user.get("aud") != st.secrets["auth"]["client_id"]:
        clear_session()
        raise PermissionError("Invalid application identity.")

    if user.get("email_verified") is not True:
        clear_session()
        raise PermissionError("Please verify your email.")

    user_id = user.get("sub")

    if not user_id:
        clear_session()
        raise PermissionError("Missing user identity.")

    now = time.time()

    if now >= user.get("exp", 0):
        logout()
        raise PermissionError("Login expired.")

    owner_id = f"USER-{user_id}"

    previous_owner = st.session_state.get("owner_id")

    if previous_owner != owner_id:
        clear_session()

    last_seen = st.session_state.get("owner_last_seen", now)

    if now - last_seen > SESSION_TIMEOUT_SECONDS:
        logout()
        raise PermissionError("Session timed out.")

    st.session_state["owner_id"] = owner_id
    st.session_state["owner_last_seen"] = now

    return owner_id


def verify_owner(owner_id):
    """Prevent access to another owner's resources."""

    if require_owner() != owner_id:
        raise PermissionError("Access denied.")

    return owner_id


def show_login_page():
    """Display the SafeCopy login interface."""

    left, center, right = st.columns([1, 1.4, 1])

    with center:

        with st.container(border=True):

            st.title("🔐 SafeCopy")

            st.subheader("Your privacy. Your control.")

            st.write(
                "Securely share documents and manage "
                "access to your protected copies."
            )

            if st.user.is_logged_in:
                st.error("Unable to verify your account.")
                st.button("Log out", on_click=logout)
                return

            st.button(
                "Sign in or Create Account",
                on_click=st.login,
                type="primary",
                width="stretch"
            )

            st.caption(
                "Secure authentication powered by Amazon Cognito"
            )