"""Shared settings (M1 + M3). Values come from .env locally and from Streamlit secrets when hosted."""
import os

from dotenv import load_dotenv

load_dotenv()  # never overrides variables that are already set


def _get(name, default=""):
    # A blank line in .env ("NAME=") counts as "not set".
    return (os.environ.get(name) or default).strip()


AWS_DEFAULT_REGION = _get("AWS_DEFAULT_REGION", "ap-southeast-2")
S3_BUCKET_NAME = _get("S3_BUCKET_NAME")
DYNAMODB_SHARES_TABLE = _get("DYNAMODB_SHARES_TABLE", "SafeCopyShares")
DYNAMODB_EVENTS_TABLE = _get("DYNAMODB_EVENTS_TABLE", "SafeCopyEvents")
APP_BASE_URL = _get("APP_BASE_URL", "http://localhost:8501").rstrip("/")

# Demo owner login. The hash is made with scripts/hash_password.py.
OWNER_ID = _get("OWNER_ID", "USER-001")
OWNER_USERNAME = _get("OWNER_USERNAME", "riya")
OWNER_PASSWORD_HASH = _get("OWNER_PASSWORD_HASH")
