"""T4: shipment cleaning."""
from __future__ import annotations

import json
import pathlib
import pandas as pd

from .parsing import (
    normalize_phone,
    parse_amount,
    parse_date,
    parse_datetime,
    parse_weight
)

CLEAN_COLUMNS = [
    "shipment_id", "customer_phone", "carrier_code",
    "origin_city", "dest_city", "created_at",
    "promised_date", "weight_kg", "cost",
    "currency", "status", "updated_at"
]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    d = pathlib.Path(data_dir)

    carriers = json.loads(
        (d / "carriers.json").read_text(encoding="utf-8")
    )["carriers"]

    cities = json.loads(
        (d / "cities.json").read_text(encoding="utf-8")
    )

    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8"
    )


def clean_shipments(
    raw: pd.DataFrame,
    carriers: list[dict],
    cities: dict
) -> tuple[pd.DataFrame, pd.DataFrame]:

    clean = []
    rejects = []

    carrier_codes = {
        c["code"].strip().upper()
        for c in carriers
    }

    city_map = {}

    for canonical, aliases in cities.items():
        city_map[canonical.strip().casefold()] = canonical

        for alias in aliases:
            city_map[alias.strip().casefold()] = canonical

    valid_statuses = {
        "created",
        "in_transit",
        "delivered",
        "cancelled",
        "lost"
    }

    raw = raw.copy()
    raw["row"] = range(1, len(raw) + 1)
    raw["shipment_id"] = raw["shipment_id"].str.strip()

    def reject(r, reason):
        rejects.append({
            "row": r.row,
            "shipment_id": r.shipment_id,
            "reason": reason
        })

    # Step 1: Missing ID
    missing = raw["shipment_id"] == ""

    for r in raw[missing].itertuples(index=False):
        reject(r, "MISSING_ID")

    raw = raw[~missing]

    # Step 2: Keep latest version
    raw = raw.sort_values(["updated_at", "row"])

    raw = raw.drop_duplicates(
        subset="shipment_id",
        keep="last"
    )

    # Step 3: Validate
    for r in raw.itertuples(index=False):

        # BAD_DATE
        try:
            created_at = parse_datetime(r.created_at)
            promised_date = parse_date(r.promised_date)

            if created_at is None:
                raise ValueError()

        except ValueError:
            reject(r, "BAD_DATE")
            continue

        # BAD_WEIGHT
        try:
            weight = parse_weight(r.weight_kg)

            if weight is None or weight <= 0:
                raise ValueError()

        except ValueError:
            reject(r, "BAD_WEIGHT")
            continue

        # BAD_COST
        try:
            cost = parse_amount(r.cost)

            if cost is None or cost <= 0:
                raise ValueError()

        except ValueError:
            reject(r, "BAD_COST")
            continue

        # UNKNOWN_CARRIER
        carrier = r.carrier_code.strip().upper()

        if carrier not in carrier_codes:
            reject(r, "UNKNOWN_CARRIER")
            continue

        # UNKNOWN_CITY
        origin = city_map.get(
            r.origin_city.strip().casefold()
        )

        dest = city_map.get(
            r.dest_city.strip().casefold()
        )

        if origin is None or dest is None:
            reject(r, "UNKNOWN_CITY")
            continue

        # BAD_STATUS
        status = (
            r.status.strip()
            .lower()
            .replace("-", "_")
            .replace(" ", "_")
        )

        if status == "canceled":
            status = "cancelled"

        if status not in valid_statuses:
            reject(r, "BAD_STATUS")
            continue

        # Valid shipment
        clean.append({
            "shipment_id": r.shipment_id,
            "customer_phone": normalize_phone(
                r.customer_phone
            ),
            "carrier_code": carrier,
            "origin_city": origin,
            "dest_city": dest,
            "created_at": created_at,
            "promised_date": promised_date,
            "weight_kg": weight,
            "cost": cost,
            "currency": r.currency.strip().upper(),
            "status": status,
            "updated_at": parse_datetime(r.updated_at)
        })

    clean_df = pd.DataFrame(
        clean,
        columns=CLEAN_COLUMNS
    )

    rejects_df = pd.DataFrame(
        rejects,
        columns=["row", "shipment_id", "reason"]
    )

    clean_df = clean_df.sort_values(
        "shipment_id"
    ).reset_index(drop=True)

    rejects_df = rejects_df.sort_values(
        "row"
    ).reset_index(drop=True)
    

    return clean_df, rejects_df