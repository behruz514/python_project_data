"""T10: the pipeline."""
from __future__ import annotations

import argparse
import sys
import json
from pathlib import Path

import pandas as pd

from shipfast.cleaning import (
    load_reference,
    read_shipments,
    clean_shipments
)
from shipfast.events import (
    read_events,
    delivery_metrics
)
from shipfast.api import ApiClient
from shipfast.report import carrier_report
from shipfast.load import load_shipments


def main(argv=None) -> int:

    ap = argparse.ArgumentParser()

    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--dsn")

    a = ap.parse_args(argv)

    data = Path(a.data)
    out = Path(a.out)

    out.mkdir(parents=True, exist_ok=True)

    # T1-T4: Cleaning

    carriers, cities = load_reference(data)

    raw = read_shipments(data / "shipments.csv")

    clean, rejects = clean_shipments(
        raw, carriers, cities
    )

    # T5-T6: Events and metrics

    events, stats = read_events(data / "events")

    metrics = delivery_metrics(clean, events)

    # T7-T8: API and report

    api = ApiClient(a.api_url, a.api_key)

    report = carrier_report(
        clean, metrics, carriers, api.get_rate
    )

    customers = api.get_all_customers()

    # T9: Optional PostgreSQL

    if a.dsn:
        load_shipments(clean, a.dsn)

    # Clean shipments CSV

    clean_out = clean.copy()

    for col in ["created_at", "updated_at"]:
        clean_out[col] = clean_out[col].map(
            lambda x: x.strftime("%Y-%m-%d %H:%M:%S")
            if pd.notna(x) else ""
        )

    clean_out["promised_date"] = clean_out[
        "promised_date"
    ].map(
        lambda x: x.strftime("%Y-%m-%d")
        if pd.notna(x) else ""
    )

    clean_out["weight_kg"] = clean_out[
        "weight_kg"
    ].map(lambda x: f"{x:.3f}")

    clean_out["cost"] = clean_out["cost"].map(
        lambda x: f"{x:.2f}"
    )

    clean_out.to_csv(
        out / "clean_shipments.csv",
        index=False
    )

    # Rejects CSV

    rejects.to_csv(
        out / "rejects.csv",
        index=False
    )

    # Delivery metrics CSV

    metrics_out = metrics.copy()

    metrics_out["delivered_at"] = metrics_out[
        "delivered_at"
    ].map(
        lambda x: x.strftime("%Y-%m-%d %H:%M:%S")
        if pd.notna(x) else ""
    )

    metrics_out["transit_hours"] = metrics_out[
        "transit_hours"
    ].map(
        lambda x: f"{x:.2f}"
        if pd.notna(x) else ""
    )

    metrics_out["on_time"] = metrics_out[
        "on_time"
    ].map(
        lambda x: str(bool(x)).lower()
        if pd.notna(x) else ""
    )

    metrics_out.to_csv(
        out / "delivery_metrics.csv",
        index=False
    )

    # Carrier report CSV

    report_out = report.copy()

    formats = {
        "on_time_rate": 4,
        "avg_transit_hours": 2,
        "revenue_usd": 2
    }

    for col, digits in formats.items():
        report_out[col] = report_out[col].map(
            lambda x: f"{x:.{digits}f}"
            if pd.notna(x) else ""
        )

    report_out.to_csv(
        out / "carrier_report.csv",
        index=False
    )

    # Summary JSON

    summary = {
        "rows_read": len(raw),
        "clean": len(clean),
        "rejected": len(rejects),
        "rejects_by_reason": {
            str(k): int(v)
            for k, v in
            rejects["reason"].value_counts().items()
        },
        "events": stats,
        "customers": len(customers)
    }

    with open(
        out / "summary.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            summary,
            f,
            indent=2,
            ensure_ascii=False
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())