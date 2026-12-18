"""SafeCopy Streamlit and Amazon Cognito logout compatibility."""

import sys
from urllib.parse import urlencode, urlparse

import streamlit.auth_util as auth_util

from config.settings import APP_BASE_URL


COGNITO_DOMAIN = (
    "safecopy-auth-2026-6littguvk"
    ".auth.ap-southeast-2.amazoncognito.com"
)

CLIENT_ID = "7id1lkdeb2ob15favc3rj54bq7"

LOGOUT_URL = APP_BASE_URL.rstrip("/") + "/"


_original_logout_url = getattr(
    auth_util,
    "_safecopy_original_logout_url",
    auth_util.build_logout_url
)


def cognito_logout_url(
    end_session_endpoint,
    client_id,
    post_logout_redirect_uri,
    id_token=None,
):

    parsed = urlparse(end_session_endpoint)

    if (
        parsed.scheme == "https"
        and parsed.hostname == COGNITO_DOMAIN
        and client_id == CLIENT_ID
    ):

        params = {
            "client_id": client_id,
            "logout_uri": LOGOUT_URL,
        }

        return (
            f"https://{COGNITO_DOMAIN}/logout?"
            + urlencode(params)
        )

    return _original_logout_url(
        end_session_endpoint,
        client_id,
        post_logout_redirect_uri,
        id_token,
    )


def install_cognito_logout():
    """Install the Cognito logout compatibility fix once."""

    if getattr(
        auth_util,
        "_safecopy_logout_installed",
        False
    ):
        return

    auth_util._safecopy_original_logout_url = (
        _original_logout_url
    )

    auth_util.build_logout_url = cognito_logout_url

    for name, module in list(sys.modules.items()):

        if name.startswith("streamlit.web.server"):

            if (
                getattr(module, "build_logout_url", None)
                is _original_logout_url
            ):
                module.build_logout_url = cognito_logout_url

    auth_util._safecopy_logout_installed = True


if __name__ == "__main__":

    install_cognito_logout()

    from streamlit.web import cli

    cli.main()