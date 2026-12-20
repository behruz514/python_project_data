import pandas as pd

REPORT_COLUMNS = [
    "carrier_code", "carrier_name", "shipments",
    "delivered", "on_time_rate",
    "avg_transit_hours", "revenue_usd"
]


def carrier_report(
    clean: pd.DataFrame,
    metrics: pd.DataFrame,
    carriers: list[dict],
    get_rate
) -> pd.DataFrame:

    active = clean[clean["status"] != "cancelled"]

    merged = active.merge(
        metrics,
        on="shipment_id",
        how="left"
    )

    rows = []

    for carrier in carriers:

        code = carrier["code"]
        name = carrier["name"]

        group = merged[merged["carrier_code"] == code]

        shipments = len(group)

        delivered = group[
            group["delivered_at"].notna()
        ]

        delivered_count = len(delivered)

        on_time = group["on_time"].dropna()

        on_time_rate = (
            round(float(on_time.mean()), 4)
            if len(on_time) > 0 else None
        )

        hours = delivered["transit_hours"].dropna()

        avg_hours = (
            round(float(hours.mean()), 2)
            if len(hours) > 0 else None
        )

        revenue = 0.0

        for row in group.itertuples(index=False):

            rate = get_rate(
                row.created_at.date(),
                row.currency
            )

            revenue += float(row.cost) / rate

        rows.append({
            "carrier_code": code,
            "carrier_name": name,
            "shipments": shipments,
            "delivered": delivered_count,
            "on_time_rate": on_time_rate,
            "avg_transit_hours": avg_hours,
            "revenue_usd": round(revenue, 2)
        })

    return pd.DataFrame(
        rows,
        columns=REPORT_COLUMNS,
        dtype=object
    ).sort_values("carrier_code").reset_index(drop=True)