"""Small cache: DynamoDB when TABLE_NAME is set, memory otherwise. Failures never break a request."""
import json
import os
import time

_memory = {}


def _table():
    import boto3
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def get(key):
    """Return (value, age_seconds), or (None, None)."""
    try:
        item = _table().get_item(Key={"id": key}).get("Item") if os.environ.get("TABLE_NAME") else _memory.get(key)
        if item:
            return json.loads(item["value"]), time.time() - int(item["savedAt"])
    except Exception as error:
        print(f"cache read failed: {error}")
    return None, None


def put(key, value, keep=86400):
    item = {"id": key, "value": json.dumps(value), "savedAt": int(time.time()), "expiresAt": int(time.time()) + keep}
    try:
        if os.environ.get("TABLE_NAME"):
            _table().put_item(Item=item)
        else:
            _memory[key] = item
    except Exception as error:
        print(f"cache write failed: {error}")


def cached(key, ttl, load):
    """Fresh cache, else load(); if loading fails, fall back to an older copy."""
    value, age = get(key)
    if value is not None and age < ttl:
        return value
    try:
        fresh = load()
    except (OSError, ValueError):
        if value is not None:
            return value
        raise
    put(key, fresh)
    return fresh
