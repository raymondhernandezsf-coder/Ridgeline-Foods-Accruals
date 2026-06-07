from __future__ import annotations

import csv
from io import StringIO

from .models import AccrualRunResult


def shipment_detail_csv(result: AccrualRunResult) -> str:
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "shipment_id",
            "carrier",
            "base_charge",
            "fuel_surcharge",
            "accessorial_charge",
            "reserve_charge",
            "total_charge",
            "confidence",
            "rate_basis",
            "issues",
        ],
    )
    writer.writeheader()
    for row in result.shipment_results:
        writer.writerow(
            {
                "shipment_id": row.shipment_id,
                "carrier": row.carrier_label,
                "base_charge": row.base_charge,
                "fuel_surcharge": row.fuel_surcharge,
                "accessorial_charge": row.accessorial_charge,
                "reserve_charge": row.reserve_charge,
                "total_charge": row.total_charge,
                "confidence": row.confidence,
                "rate_basis": row.rate_basis,
                "issues": "; ".join(row.issues),
            }
        )
    return output.getvalue()


def carrier_summary_csv(result: AccrualRunResult) -> str:
    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "carrier",
            "shipments",
            "base_charge",
            "fuel_surcharge",
            "accessorial_charge",
            "reserve_charge",
            "total_charge",
            "confidence_low",
            "confidence_high",
            "issue_count",
        ],
    )
    writer.writeheader()
    for row in result.carrier_summaries:
        writer.writerow(
            {
                "carrier": row.carrier_label,
                "shipments": row.shipments,
                "base_charge": row.base_charge,
                "fuel_surcharge": row.fuel_surcharge,
                "accessorial_charge": row.accessorial_charge,
                "reserve_charge": row.reserve_charge,
                "total_charge": row.total_charge,
                "confidence_low": row.confidence_low,
                "confidence_high": row.confidence_high,
                "issue_count": row.issue_count,
            }
        )
    return output.getvalue()

