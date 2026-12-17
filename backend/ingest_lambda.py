import json
import os

import boto3

from data_logic.openaq import fetch_readings
from grounds_config import CITY_CENTRE


def handler(event, context):
    readings = fetch_readings(os.environ["OPENAQ_API_KEY"], CITY_CENTRE)
    if not readings:  # keep the last good snapshot
        return {"saved": 0}
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    table.put_item(Item={"id": "latest", "readings": json.dumps(readings)})
    return {"saved": len(readings)}
