from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from .engine import RatingEngine, money
from .models import InvoiceLine, Shipment
from .parsers import load_invoice_lines, load_shipments


def invoice_line_to_shipment(line: InvoiceLine, index: int) -> Shipment:
    accessorial = line.accessorial_detail.strip()
    residential = "residential" in accessorial.lower()
    return Shipment(
        shipment_id=f"MARCH-{index:04d}-{line.shipment_ref}",
        ship_date=date(2026, 3, min(28, (index % 28) + 1)),
        origin_city="Denver",
        origin_state="CO",
        destination_city=line.destination_city,
        destination_state=line.destination_state,
        destination_zip=line.destination_zip,
        carrier_raw=line.carrier,
        service_level_raw="Standard",
        weight_lbs=line.weight_lbs,
        units=None,
        residential=residential,
        special_handling=accessorial,
    )


def build_invoice_month_fixture(invoice_lines: list[InvoiceLine], service_month: str) -> tuple[list[Shipment], dict[str, Decimal]]:
    month_lines = [line for line in invoice_lines if line.service_month == service_month]
    shipments = [invoice_line_to_shipment(line, index + 1) for index, line in enumerate(month_lines)]
    actual_totals: dict[str, Decimal] = defaultdict(Decimal)
    for line in month_lines:
        actual_totals[line.carrier] += line.total_charge
    return shipments, dict(actual_totals)


def backtest_invoice_month(invoice_path: Path, service_month: str) -> dict[str, object]:
    invoice_lines = load_invoice_lines(invoice_path)
    shipments, actual_totals = build_invoice_month_fixture(invoice_lines, service_month)
    result = RatingEngine().run_accrual(shipments, service_month)
    carrier_rows = []

    for summary in result.carrier_summaries:
        actual = actual_totals.get(summary.carrier_label, Decimal("0"))
        variance = money(summary.total_charge - actual)
        variance_pct = Decimal("0") if actual == 0 else money((variance / actual) * Decimal("100"))
        carrier_rows.append(
            {
                "carrier": summary.carrier_label,
                "shipments": summary.shipments,
                "estimated_total": summary.total_charge,
                "actual_total": money(actual),
                "variance": variance,
                "variance_pct": variance_pct,
                "confidence_low": summary.confidence_low,
                "confidence_high": summary.confidence_high,
                "issue_count": summary.issue_count,
            }
        )

    total_actual = money(sum(actual_totals.values(), Decimal("0")))
    total_variance = money(result.total_accrual - total_actual)
    total_variance_pct = Decimal("0") if total_actual == 0 else money((total_variance / total_actual) * Decimal("100"))

    return {
        "service_month": service_month,
        "shipments": len(shipments),
        "estimated_total": result.total_accrual,
        "actual_total": total_actual,
        "variance": total_variance,
        "variance_pct": total_variance_pct,
        "carrier_rows": carrier_rows,
    }


def carrier_calibrated_backtest(invoice_path: Path, service_month: str, training_months: list[str]) -> dict[str, object]:
    invoice_lines = load_invoice_lines(invoice_path)
    engine = RatingEngine()
    estimated_training: dict[str, Decimal] = defaultdict(Decimal)
    actual_training: dict[str, Decimal] = defaultdict(Decimal)

    for month in training_months:
        train_shipments, train_actuals = build_invoice_month_fixture(invoice_lines, month)
        train_result = engine.run_accrual(train_shipments, month)
        for summary in train_result.carrier_summaries:
            estimated_training[summary.carrier_label] += summary.total_charge
        for carrier, actual in train_actuals.items():
            actual_training[carrier] += actual

    calibration_factors = {
        carrier: actual_training[carrier] / estimated_training[carrier]
        for carrier in actual_training
        if estimated_training[carrier] != 0
    }

    test_shipments, test_actuals = build_invoice_month_fixture(invoice_lines, service_month)
    test_result = engine.run_accrual(test_shipments, service_month)
    carrier_rows = []
    estimated_total = Decimal("0")

    for summary in test_result.carrier_summaries:
        factor = calibration_factors.get(summary.carrier_label, Decimal("1"))
        calibrated_estimate = money(summary.total_charge * factor)
        estimated_total += calibrated_estimate
        actual = money(test_actuals.get(summary.carrier_label, Decimal("0")))
        variance = money(calibrated_estimate - actual)
        variance_pct = Decimal("0") if actual == 0 else money((variance / actual) * Decimal("100"))
        carrier_rows.append(
            {
                "carrier": summary.carrier_label,
                "shipments": summary.shipments,
                "raw_estimated_total": summary.total_charge,
                "calibration_factor": factor.quantize(Decimal("0.0001")),
                "estimated_total": calibrated_estimate,
                "actual_total": actual,
                "variance": variance,
                "variance_pct": variance_pct,
                "issue_count": summary.issue_count,
            }
        )

    actual_total = money(sum(test_actuals.values(), Decimal("0")))
    total_variance = money(estimated_total - actual_total)
    total_variance_pct = Decimal("0") if actual_total == 0 else money((total_variance / actual_total) * Decimal("100"))

    return {
        "service_month": service_month,
        "training_months": training_months,
        "shipments": len(test_shipments),
        "estimated_total": money(estimated_total),
        "actual_total": actual_total,
        "variance": total_variance,
        "variance_pct": total_variance_pct,
        "carrier_rows": carrier_rows,
    }


def write_march_fixture(invoice_path: Path, output_dir: Path) -> tuple[Path, Path]:
    invoice_lines = load_invoice_lines(invoice_path)
    shipments, actual_totals = build_invoice_month_fixture(invoice_lines, "March 2026")
    output_dir.mkdir(parents=True, exist_ok=True)
    shipments_path = output_dir / "march_shipments_from_invoices.csv"
    actuals_path = output_dir / "march_actual_totals.csv"

    with shipments_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "shipment_id",
                "date",
                "origin_city",
                "origin_state",
                "destination_city",
                "destination_state",
                "destination_zip",
                "carrier",
                "service_level",
                "weight_lbs",
                "units",
                "residential",
                "special_handling",
            ],
        )
        writer.writeheader()
        for shipment in shipments:
            writer.writerow(
                {
                    "shipment_id": shipment.shipment_id,
                    "date": shipment.ship_date.isoformat(),
                    "origin_city": shipment.origin_city,
                    "origin_state": shipment.origin_state,
                    "destination_city": shipment.destination_city,
                    "destination_state": shipment.destination_state,
                    "destination_zip": shipment.destination_zip,
                    "carrier": shipment.carrier_raw,
                    "service_level": shipment.service_level_raw,
                    "weight_lbs": shipment.weight_lbs,
                    "units": shipment.units or "",
                    "residential": str(shipment.residential).upper(),
                    "special_handling": shipment.special_handling,
                }
            )

    with actuals_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["service_month", "carrier", "actual_total"])
        writer.writeheader()
        for carrier, actual_total in sorted(actual_totals.items()):
            writer.writerow({"service_month": "March 2026", "carrier": carrier, "actual_total": money(actual_total)})

    return shipments_path, actuals_path


def backtest_from_shipment_fixture(shipments_path: Path, actuals_path: Path, service_month: str) -> dict[str, object]:
    shipments = load_shipments(shipments_path)
    actual_totals: dict[str, Decimal] = {}
    with actuals_path.open(newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            if row["service_month"] == service_month:
                actual_totals[row["carrier"]] = Decimal(row["actual_total"])

    result = RatingEngine().run_accrual(shipments, service_month)
    carrier_rows = []
    for summary in result.carrier_summaries:
        actual = actual_totals.get(summary.carrier_label, Decimal("0"))
        variance = money(summary.total_charge - actual)
        variance_pct = Decimal("0") if actual == 0 else money((variance / actual) * Decimal("100"))
        carrier_rows.append(
            {
                "carrier": summary.carrier_label,
                "shipments": summary.shipments,
                "estimated_total": summary.total_charge,
                "actual_total": money(actual),
                "variance": variance,
                "variance_pct": variance_pct,
                "confidence_low": summary.confidence_low,
                "confidence_high": summary.confidence_high,
                "issue_count": summary.issue_count,
            }
        )

    total_actual = money(sum(actual_totals.values(), Decimal("0")))
    total_variance = money(result.total_accrual - total_actual)
    total_variance_pct = Decimal("0") if total_actual == 0 else money((total_variance / total_actual) * Decimal("100"))
    return {
        "service_month": service_month,
        "shipments": len(shipments),
        "estimated_total": result.total_accrual,
        "actual_total": total_actual,
        "variance": total_variance,
        "variance_pct": total_variance_pct,
        "carrier_rows": carrier_rows,
    }


def result_as_plain_dict(result: dict[str, object]) -> dict[str, object]:
    def convert(value: object) -> object:
        if isinstance(value, Decimal):
            return str(value)
        if isinstance(value, list):
            return [convert(item) for item in value]
        if isinstance(value, dict):
            return {key: convert(item) for key, item in value.items()}
        return value

    return convert(result)  # type: ignore[return-value]
