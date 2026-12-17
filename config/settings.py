import os
from dotenv import load_dotenv
load_dotenv()
AWS_PROFILE=os.getenv("AWS_PROFILE","safecopy")
AWS_DEFAULT_REGION=os.getenv("AWS_DEFAULT_REGION","ap-southeast-2")
S3_BUCKET_NAME=os.getenv("S3_BUCKET_NAME","").strip()
DYNAMODB_SHARES_TABLE=os.getenv("DYNAMODB_SHARES_TABLE","")
DYNAMODB_EVENTS_TABLE=os.getenv("DYNAMODB_EVENTS_TABLE","")
APP_BASE_URL=os.getenv("APP_BASE_URL","http://localhost:8501")
LOCAL_STORAGE=os.getenv("SAFECOPY_LOCAL_STORAGE",".safecopy-local")
