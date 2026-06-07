from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .models import DeniseBaseline, InvoiceLine, Shipment


def parse_date(value: str) -> date:
    return datetime.strptime(value.strip(), "%Y-%m-%d").date()


def parse_decimal(value: str | None) -> Decimal | None:
    if value is None or value == "":
        return None
    cleaned = value.strip().replace("$", "").replace(",", "").replace("/lb", "")
    if cleaned == "":
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal value: {value}") from exc


def parse_int(value: str | None) -> int | None:
    if value is None or value.strip() == "":
        return None
    return int(Decimal(value.strip()))


def parse_bool(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"true", "yes", "y", "1"}


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def load_shipments(path: Path) -> list[Shipment]:
    shipments: list[Shipment] = []
    for row in read_csv_rows(path):
        shipments.append(
            Shipment(
                shipment_id=row["shipment_id"].strip(),
                ship_date=parse_date(row["date"]),
                origin_city=row["origin_city"].strip(),
                origin_state=row["origin_state"].strip(),
                destination_city=row["destination_city"].strip(),
                destination_state=row["destination_state"].strip(),
                destination_zip=row["destination_zip"].strip(),
                carrier_raw=row["carrier"].strip(),
                service_level_raw=row["service_level"].strip(),
                weight_lbs=parse_decimal(row.get("weight_lbs")),
                units=parse_int(row.get("units")),
                residential=parse_bool(row.get("residential")),
                special_handling=(row.get("special_handling") or "").strip(),
            )
        )
    return shipments


def load_invoice_lines(path: Path) -> list[InvoiceLine]:
    lines: list[InvoiceLine] = []
    for row in read_csv_rows(path):
        lines.append(
            InvoiceLine(
                invoice_id=row["invoice_id"].strip(),
                carrier=row["carrier"].strip(),
                invoice_date=parse_date(row["invoice_date"]),
                service_month=row["service_month"].strip(),
                shipment_ref=row["shipment_ref"].strip(),
                destination_city=row["destination_city"].strip(),
                destination_state=row["destination_state"].strip(),
                destination_zip=row["destination_zip"].strip(),
                weight_lbs=parse_decimal(row["weight_lbs"]) or Decimal("0"),
                base_charge=parse_decimal(row["base_charge"]) or Decimal("0"),
                fuel_surcharge=parse_decimal(row["fuel_surcharge"]) or Decimal("0"),
                accessorial_fees=parse_decimal(row["accessorial_fees"]) or Decimal("0"),
                accessorial_detail=(row.get("accessorial_detail") or "").strip(),
                adjustments=parse_decimal(row["adjustments"]) or Decimal("0"),
                total_charge=parse_decimal(row["total_charge"]) or Decimal("0"),
            )
        )
    return lines


def load_denise_baselines(path: Path) -> list[DeniseBaseline]:
    baselines: list[DeniseBaseline] = []
    for row in read_csv_rows(path):
        baselines.append(
            DeniseBaseline(
                month=row["month"].strip(),
                carrier=row["carrier"].strip(),
                accrual_estimate=parse_decimal(row["accrual_estimate"]) or Decimal("0"),
                actual_invoiced=parse_decimal(row["actual_invoiced"]) or Decimal("0"),
                variance_dollars=parse_decimal(row["variance_dollars"]) or Decimal("0"),
                variance_pct=parse_decimal(row["variance_pct"]) or Decimal("0"),
                notes=(row.get("notes") or "").strip(),
            )
        )
    return baselines

