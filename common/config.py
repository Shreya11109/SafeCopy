from config.settings import *
def aws_bucket(): return S3_BUCKET_NAME
def aws_region(): return AWS_DEFAULT_REGION
def local_storage_dir(): return LOCAL_STORAGE
def use_local_fallback(): return not bool(S3_BUCKET_NAME)
