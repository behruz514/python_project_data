import json
import pathlib
import pandas as pd

from .parsing import parse_datetime

def read_events(folder) -> tuple[pd.DataFrame, dict]:

    events = []
    seen = set()

    stats = {
        "files": 0,
        "lines": 0,
        "bad_lines": 0,
        "duplicates": 0,
        "events": 0
    }

    columns = [
        "event_id", "shipment_id", "type", "ts"
    ]

    files = sorted(pathlib.Path(folder).glob("*.jsonl"))

    for path in files:

        stats["files"] += 1

        with path.open("r", encoding="utf-8") as f:

            for line in f:

                line = line.strip()

                if not line:
                    continue

                stats["lines"] += 1

                try:
                    event = json.loads(line)

                    if not isinstance(event, dict):
                        raise ValueError()

                    if any(
                        key not in event or not event[key]
                        for key in columns
                    ):
                        raise ValueError()

                    ts = parse_datetime(event["ts"])

                    if ts is None:
                        raise ValueError()

                except (ValueError, TypeError):
                    stats["bad_lines"] += 1
                    continue

                event_id = event["event_id"]

                if event_id in seen:
                    stats["duplicates"] += 1
                    continue

                seen.add(event_id)

                events.append({
                    "event_id": event_id,
                    "shipment_id": event["shipment_id"],
                    "type": event["type"],
                    "ts": ts
                })

    df = pd.DataFrame(events, columns=columns)

    df = df.sort_values(
        ["ts", "event_id"]
    ).reset_index(drop=True)

    stats["events"] = len(df)

    return df, stats




def delivery_metrics(clean: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """T6. One row per clean shipment: shipment_id, delivered_at, transit_hours, on_time."""
    raise NotImplementedError
