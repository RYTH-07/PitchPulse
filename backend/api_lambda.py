import json
import os
from datetime import datetime, timezone

import boto3

from data_logic.rules import rank
from grounds_config import GROUNDS


def handler(event, context):
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    item = table.get_item(Key={"id": "latest"}).get("Item")
    readings = json.loads(item["readings"]) if item else []
    now = datetime.now(timezone.utc)  # rank at read time so ages are never frozen
    body = {"generatedAt": now.isoformat(), "grounds": rank(GROUNDS, readings, now)}
    return {"statusCode": 200, "headers": {"content-type": "application/json"}, "body": json.dumps(body)}
