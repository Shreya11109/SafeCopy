
import os
from dotenv import load_dotenv

load_dotenv()


def _get(name, default=""):
    value = os.environ.get(name)
    return (default if value is None else value).strip()


# Empty AWS_PROFILE explicitly disables named-profile selection in hosted runtimes.
AWS_PROFILE = _get("AWS_PROFILE", "safecopy") or None
AWS_DEFAULT_REGION = _get("AWS_DEFAULT_REGION", "ap-southeast-2")
S3_BUCKET_NAME = _get("S3_BUCKET_NAME")

DYNAMODB_SHARES_TABLE = _get("DYNAMODB_SHARES_TABLE", "SafeCopyShares")
DYNAMODB_EVENTS_TABLE = _get("DYNAMODB_EVENTS_TABLE", "SafeCopyEvents")

APP_BASE_URL = _get("APP_BASE_URL", "http://localhost:8501").rstrip("/")

LOCAL_STORAGE = _get("SAFECOPY_LOCAL_STORAGE", ".safecopy-local")

OWNER_ID = _get("OWNER_ID", "USER-001")
OWNER_USERNAME = _get("OWNER_USERNAME", "riya")
OWNER_PASSWORD_HASH = _get("OWNER_PASSWORD_HASH")

SAFECOPY_ALLOW_LOCAL_STORAGE = (
    _get("SAFECOPY_ALLOW_LOCAL_STORAGE", "false").lower() in ("1", "true", "yes")
)
