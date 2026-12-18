"""All DynamoDB reads and writes for shares and access events."""
import random
import threading
import time
from decimal import Decimal
from functools import lru_cache

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from backend.cognito_auth import verify_owner
from config import settings

OWNER_INDEX = "owner_id-created_at-index"
_INTERNAL_FIELDS = {"token_hash", "event_key"}  # never leave the backend
# DynamoDB conditional transactions remain the distributed source of truth.
# This keyed lock also serializes concurrent threads sharing a local SDK client
# (including moto tests and single-process Streamlit workers).
_reservation_locks = {}
_reservation_locks_guard = threading.Lock()

def _reservation_lock(copy_id):
    with _reservation_locks_guard:
        return _reservation_locks.setdefault(copy_id, threading.Lock())


@lru_cache(maxsize=1)
def _dynamodb():
    return boto3.resource("dynamodb", region_name=settings.AWS_DEFAULT_REGION)


def _shares():
    return _dynamodb().Table(settings.DYNAMODB_SHARES_TABLE)


def _events():
    return _dynamodb().Table(settings.DYNAMODB_EVENTS_TABLE)


def _public(item):
    """Drop internal fields and turn DynamoDB Decimals into ints."""
    return {
        key: int(value) if isinstance(value, Decimal) else value
        for key, value in item.items()
        if key not in _INTERNAL_FIELDS
    }


def _query_all(table, **kwargs):
    """Follow pagination so long histories are not cut off."""
    items = []
    while True:
        page = table.query(**kwargs)
        items += page["Items"]
        if "LastEvaluatedKey" not in page:
            return items
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def make_event(copy_id, event_type, timestamp, event_id):
    return {
        "copy_id": copy_id,
        "event_key": f"{timestamp}#{event_id}",
        "event_id": event_id,
        "timestamp": timestamp,
        "event_type": event_type,
    }


# ---------- Owner functions (used by M4) ----------

def get_all_shares(owner_id):
    """The owner's shares, newest first. Raises on a failed read."""
    verify_owner(owner_id)
    items = _query_all(
        _shares(),
        IndexName=OWNER_INDEX,
        KeyConditionExpression=Key("owner_id").eq(owner_id),
        ScanIndexForward=False,
    )
    return [_public(item) for item in items]


def get_access_logs(owner_id, copy_id):
    """Events for one copy, oldest first. Raises PermissionError if it is not the owner's."""
    verify_owner(owner_id)
    share = get_share_internal(copy_id)
    if not share or share["owner_id"] != owner_id:
        raise PermissionError("No such copy for this owner.")
    items = _query_all(
        _events(),
        KeyConditionExpression=Key("copy_id").eq(copy_id),
        ConsistentRead=True,
    )
    return [_public(item) for item in items]


# ---------- Internal functions (M3 only) ----------

def get_share_internal(copy_id):
    """The full record INCLUDING token_hash. Never pass it to another module's UI."""
    return _shares().get_item(Key={"copy_id": copy_id}, ConsistentRead=True).get("Item")


def insert_share(item):
    """Save a new share. Fails if the copy_id is already used."""
    _shares().put_item(Item=item, ConditionExpression="attribute_not_exists(copy_id)")


def get_event(copy_id, event_key):
    key = {"copy_id": copy_id, "event_key": event_key}
    return _events().get_item(Key=key, ConsistentRead=True).get("Item")


def record_event(event):
    """Save one event. Saving the same event twice changes nothing."""
    try:
        _events().put_item(Item=event, ConditionExpression="attribute_not_exists(copy_id)")
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise


def _update_share_with_event(copy_id, update, condition, values, event):
    """Update a share and add its event together: both happen or neither does.

    Returns False if a condition was not met. Retries when another request is
    changing the same share at the same moment.
    """
    operations = [
        {"Update": {
            "TableName": settings.DYNAMODB_SHARES_TABLE,
            "Key": {"copy_id": copy_id},
            "UpdateExpression": update,
            "ConditionExpression": condition,
            "ExpressionAttributeValues": values,
        }},
        {"Put": {
            "TableName": settings.DYNAMODB_EVENTS_TABLE,
            "Item": event,
            "ConditionExpression": "attribute_not_exists(copy_id)",
        }},
    ]
    attempts = 6
    for attempt in range(attempts):
        try:
            _dynamodb().meta.client.transact_write_items(TransactItems=operations)
            return True
        except ClientError as exc:
            code = exc.response["Error"]["Code"]
            reasons = {r.get("Code") for r in exc.response.get("CancellationReasons", [])}
            if "ConditionalCheckFailed" in reasons:
                return False
            busy = code == "TransactionCanceledException" and "TransactionConflict" in reasons
            if not busy or attempt == attempts - 1:
                raise
            time.sleep(random.uniform(0.02, 0.05) * 2 ** attempt)


def reserve_view(copy_id, token_hash, now, event):
    """Use one view exactly once, guarded by a conditional transaction."""
    with _reservation_lock(copy_id):
        return _update_share_with_event(
            copy_id,
            update="SET view_count = view_count + :one",
            condition=(
                "token_hash = :hash AND revoked = :no "
                "AND expires_at > :now AND view_count < max_views"
            ),
            values={":one": 1, ":hash": token_hash, ":no": False, ":now": now},
            event=event,
        )


def mark_revoked(owner_id, copy_id, event):
    """Revoke a share, only if this owner has it and it is not revoked yet."""
    return _update_share_with_event(
        copy_id,
        update="SET revoked = :yes",
        condition="owner_id = :owner AND revoked = :no",
        values={":yes": True, ":no": False, ":owner": owner_id},
        event=event,
    )
