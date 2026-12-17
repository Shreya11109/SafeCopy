import os
from dotenv import load_dotenv
load_dotenv()
AWS_PROFILE=os.getenv("AWS_PROFILE","safecopy").strip() or None
AWS_DEFAULT_REGION=os.getenv("AWS_DEFAULT_REGION","ap-southeast-2").strip()
S3_BUCKET_NAME=os.getenv("S3_BUCKET_NAME","").strip()
DYNAMODB_SHARES_TABLE=os.getenv("DYNAMODB_SHARES_TABLE","SafeCopyShares").strip()
DYNAMODB_EVENTS_TABLE=os.getenv("DYNAMODB_EVENTS_TABLE","SafeCopyEvents").strip()
APP_BASE_URL=os.getenv("APP_BASE_URL","http://localhost:8501").strip()
LOCAL_STORAGE=os.getenv("SAFECOPY_LOCAL_STORAGE",".safecopy-local").strip()
OWNER_ID=os.getenv("OWNER_ID","").strip()
OWNER_USERNAME=os.getenv("OWNER_USERNAME","").strip()
OWNER_PASSWORD_HASH=os.getenv("OWNER_PASSWORD_HASH","").strip()
SAFECOPY_ALLOW_LOCAL_STORAGE=os.getenv("SAFECOPY_ALLOW_LOCAL_STORAGE","false").strip().lower() in {"1","true","yes"}
