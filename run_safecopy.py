import sys
from urllib.parse import urlencode, urlparse

import streamlit.auth_util as auth_util


_original_logout_url = auth_util.build_logout_url

COGNITO_DOMAIN = (
    "safecopy-auth-2026-6littguvk"
    ".auth.ap-southeast-2.amazoncognito.com"
)

CLIENT_ID = "7id1lkdeb2ob15favc3rj54bq7"

LOGOUT_URL = "http://localhost:8501/"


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
        print("SafeCopy Cognito logout triggered", flush=True)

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


if __name__ == "__main__":

    auth_util.build_logout_url = cognito_logout_url

    # Update already-loaded Streamlit logout handlers.
    for name, module in list(sys.modules.items()):
        if name.startswith("streamlit.web.server"):
            if (
                getattr(module, "build_logout_url", None)
                is _original_logout_url
            ):
                module.build_logout_url = cognito_logout_url

    from streamlit.web import cli

    cli.main()