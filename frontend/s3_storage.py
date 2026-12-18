from pathlib import Path
import re

from config.settings import (
    S3_BUCKET_NAME,
    AWS_DEFAULT_REGION,
    LOCAL_STORAGE,
    AWS_PROFILE,
    SAFECOPY_ALLOW_LOCAL_STORAGE
)

from frontend.upload import validate_png


class StorageError(RuntimeError):
    pass


def _client():
    """Create an Amazon S3 client."""

    import boto3

    return boto3.Session(
        profile_name=AWS_PROFILE or None,
        region_name=AWS_DEFAULT_REGION
    ).client("s3")


def _local_path(key):
    """Resolve a file path within the local storage directory."""

    root = Path(LOCAL_STORAGE).resolve()

    path = (root / key).resolve()

    path.relative_to(root)

    return path


# ============================================================
# UPLOAD PROTECTED DOCUMENT
# ============================================================

def upload_to_s3(image_bytes, owner_id, copy_id):

    validate_png(image_bytes)

    if (
        not owner_id
        or not copy_id
        or any(
            not re.fullmatch(r"[A-Za-z0-9_-]+", x)
            for x in (owner_id, copy_id)
        )
    ):
        raise ValueError("Invalid owner or copy ID")

    key = f"protected/{owner_id}/{copy_id}.png"

    if not S3_BUCKET_NAME and not SAFECOPY_ALLOW_LOCAL_STORAGE:
        raise StorageError(
            "Document storage is not configured."
        )

    try:

        if S3_BUCKET_NAME:

            _client().put_object(
                Bucket=S3_BUCKET_NAME,
                Key=key,
                Body=image_bytes,
                ContentType="image/png",
                ServerSideEncryption="AES256"
            )

        elif SAFECOPY_ALLOW_LOCAL_STORAGE:

            path = _local_path(key)

            path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            path.write_bytes(image_bytes)

            return "local:" + key

    except Exception as e:

        raise StorageError(
            f"Protected object upload failed: {e}"
        ) from e

    return key


# ============================================================
# RETRIEVE PROTECTED DOCUMENT
# ============================================================

def get_from_s3(s3_key):

    try:

        if s3_key.startswith("local:"):

            return _local_path(
                s3_key[6:]
            ).read_bytes()

        if not S3_BUCKET_NAME:

            raise StorageError(
                "S3 bucket is not configured"
            )

        data = _client().get_object(
            Bucket=S3_BUCKET_NAME,
            Key=s3_key
        )["Body"].read()

        validate_png(data)

        return data

    except StorageError:

        raise

    except Exception as e:

        raise StorageError(
            f"Protected object retrieval failed: {e}"
        ) from e


# ============================================================
# DELETE PROTECTED DOCUMENT
# ============================================================

def delete_from_s3(s3_key):

    try:

        if s3_key.startswith("local:"):

            _local_path(
                s3_key[6:]
            ).unlink(missing_ok=True)

            return

        if not S3_BUCKET_NAME:

            raise StorageError(
                "S3 bucket is not configured"
            )

        _client().delete_object(
            Bucket=S3_BUCKET_NAME,
            Key=s3_key
        )

    except StorageError:

        raise

    except Exception as e:

        raise StorageError(
            f"Protected object deletion failed: {e}"
        ) from e