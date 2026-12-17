"""Real data with no AWS account: writes the JSON the React app reads."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from data_logic.openaq import fetch_readings
from data_logic.rules import rank
from grounds_config import CITY_CENTRE, GROUNDS

now_readings = fetch_readings(os.environ["OPENAQ_API_KEY"], CITY_CENTRE)
now = datetime.now(timezone.utc)
out = Path(__file__).parent.parent / "frontend" / "public" / "results.json"
out.write_text(json.dumps({"generatedAt": now.isoformat(), "grounds": rank(GROUNDS, now_readings, now)}, indent=2))
print(f"{len(now_readings)} readings -> {out}")
