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




def delivery_metrics(
    clean: pd.DataFrame,
    events: pd.DataFrame
) -> pd.DataFrame:

    delivered = events[
        events["type"] == "delivered"
    ]

    merged = clean[
        ["shipment_id", "created_at"]
    ].merge(
        delivered[["shipment_id", "ts"]],
        on="shipment_id",
        how="inner"
    )

    merged = merged[
        merged["ts"] >= merged["created_at"]
    ]

    earliest = merged.groupby(
        "shipment_id"
    )["ts"].min().to_dict()

    results = []

    for r in clean.itertuples(index=False):

        delivered_at = earliest.get(r.shipment_id)

        if r.status == "cancelled":
            delivered_at = None

        transit_hours = None
        on_time = None

        if delivered_at is not None:

            transit_hours = round(
                (delivered_at - r.created_at)
                .total_seconds() / 3600,
                2
            )

            if pd.notna(r.promised_date):
                on_time = (
                    delivered_at.date() <= r.promised_date
                )

        results.append({
            "shipment_id": r.shipment_id,
            "delivered_at": delivered_at,
            "transit_hours": transit_hours,
            "on_time": on_time
        })

    df = pd.DataFrame(
        results,
        columns=[
            "shipment_id",
            "delivered_at",
            "transit_hours",
            "on_time"
        ],
        dtype=object
    )

    return df.sort_values(
        "shipment_id"
    ).reset_index(drop=True)
