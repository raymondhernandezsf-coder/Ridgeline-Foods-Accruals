from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any


Money = Decimal


@dataclass(frozen=True)
class Shipment:
    shipment_id: str
    ship_date: date
    origin_city: str
    origin_state: str
    destination_city: str
    destination_state: str
    destination_zip: str
    carrier_raw: str
    service_level_raw: str
    weight_lbs: Decimal | None
    units: int | None
    residential: bool
    special_handling: str


@dataclass(frozen=True)
class InvoiceLine:
    invoice_id: str
    carrier: str
    invoice_date: date
    service_month: str
    shipment_ref: str
    destination_city: str
    destination_state: str
    destination_zip: str
    weight_lbs: Decimal
    base_charge: Money
    fuel_surcharge: Money
    accessorial_fees: Money
    accessorial_detail: str
    adjustments: Money
    total_charge: Money


@dataclass(frozen=True)
class DeniseBaseline:
    month: str
    carrier: str
    accrual_estimate: Money
    actual_invoiced: Money
    variance_dollars: Money
    variance_pct: Decimal
    notes: str


@dataclass
class ChargeBreakdown:
    shipment_id: str
    carrier: str
    carrier_label: str
    base_charge: Money
    fuel_surcharge: Money
    accessorial_charge: Money
    reserve_charge: Money
    total_charge: Money
    rate_basis: str
    confidence: str
    issues: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CarrierSummary:
    carrier: str
    carrier_label: str
    shipments: int
    base_charge: Money
    fuel_surcharge: Money
    accessorial_charge: Money
    reserve_charge: Money
    total_charge: Money
    confidence_low: Money
    confidence_high: Money
    issue_count: int


@dataclass(frozen=True)
class AccrualRunResult:
    period: str
    shipment_results: list[ChargeBreakdown]
    carrier_summaries: list[CarrierSummary]
    total_accrual: Money
    total_confidence_low: Money
    total_confidence_high: Money
    exceptions: list[ChargeBreakdown]

