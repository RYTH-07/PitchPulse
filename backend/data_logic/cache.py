"""Small read-through cache: DynamoDB on AWS (TABLE_NAME set), plain memory otherwise."""
import json
import os
import time

_memory = {}  # key -> (expires_at, json text); also the fallback when DynamoDB is unreachable


def _table():
    name = os.environ.get("TABLE_NAME")
    if not name:
        return None
    import boto3  # only the deployed Lambda needs it
    return boto3.resource("dynamodb").Table(name)


def _read(key):
    try:
        table = _table()
        item = table.get_item(Key={"id": key}).get("Item") if table else None
        if item:
            return float(item["expiresAt"]), item["value"]
    except Exception as error:  # a broken cache must never break the request
        print(f"cache read failed for {key}: {error}")
    return _memory.get(key)


def _write(key, text, expires_at):
    _memory[key] = (expires_at, text)
    try:
        table = _table()
        if table:
            table.put_item(Item={"id": key, "value": text, "expiresAt": int(expires_at)})
    except Exception as error:
        print(f"cache write failed for {key}: {error}")


def cached(key, ttl_seconds, fetch, refresh=False):
    """Return a fresh-enough stored value, else call fetch() and store it.

    refresh=True skips the stored value, fetches live, and still stores the result so the
    next normal load gets the newest data.
    """
    if not refresh:
        hit = _read(key)
        if hit and hit[0] > time.time():
            return json.loads(hit[1])
    value = fetch()
    _write(key, json.dumps(value), time.time() + ttl_seconds)
    return value
