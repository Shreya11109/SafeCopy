"""Create the two DynamoDB tables. Safe to run again: existing tables are left alone.

Run from the project folder:  python -m scripts.create_tables
"""
import boto3

from backend.database import OWNER_INDEX
from config import settings


def _text_attributes(*names):
    return [{"AttributeName": name, "AttributeType": "S"} for name in names]


def _keys(partition, sort=None):
    keys = [{"AttributeName": partition, "KeyType": "HASH"}]
    return keys + ([{"AttributeName": sort, "KeyType": "RANGE"}] if sort else [])


def create_tables():
    client = boto3.client("dynamodb", region_name=settings.AWS_DEFAULT_REGION)
    tables = [
        {
            "TableName": settings.DYNAMODB_SHARES_TABLE,
            "AttributeDefinitions": _text_attributes("copy_id", "owner_id", "created_at"),
            "KeySchema": _keys("copy_id"),
            "GlobalSecondaryIndexes": [{
                "IndexName": OWNER_INDEX,
                "KeySchema": _keys("owner_id", "created_at"),
                "Projection": {"ProjectionType": "ALL"},
            }],
        },
        {
            "TableName": settings.DYNAMODB_EVENTS_TABLE,
            "AttributeDefinitions": _text_attributes("copy_id", "event_key"),
            "KeySchema": _keys("copy_id", "event_key"),
        },
    ]
    for table in tables:
        name = table["TableName"]
        try:
            client.create_table(BillingMode="PAY_PER_REQUEST", **table)
            print(f"Creating {name} ...")
        except client.exceptions.ResourceInUseException:
            print(f"{name} already exists")
        client.get_waiter("table_exists").wait(TableName=name)
    print(f"Both tables are ready in {settings.AWS_DEFAULT_REGION}.")


if __name__ == "__main__":
    create_tables()
