from __future__ import annotations

from decimal import Decimal
from typing import Any


CarrierConfig = dict[str, Any]


INITIAL_CARRIER_CONFIGS: dict[str, CarrierConfig] = {
    "peak": {
        "label": "Peak Logistics",
        "aliases": ["peak logistics", "peak log", "peak"],
        "reserve_pct": Decimal("0.008"),
        "confidence_pct": Decimal("0.075"),
        "weight_tiers": [
            {"label": "Under 500 lbs", "min": Decimal("0"), "max": Decimal("499.99"), "rate_per_mile": Decimal("3.25")},
            {"label": "500-2,000 lbs", "min": Decimal("500"), "max": Decimal("2000"), "rate_per_mile": Decimal("4.80")},
            {"label": "Over 2,000 lbs", "min": Decimal("2000.01"), "max": None, "rate_per_mile": Decimal("6.40")},
        ],
        "fuel_pct": Decimal("0.14"),
        "minimum_charge": Decimal("185"),
        "mileage_by_city_state": {
            ("Colorado Springs", "CO"): Decimal("70"),
            ("Cheyenne", "WY"): Decimal("100"),
            ("Pocatello", "ID"): Decimal("440"),
            ("Idaho Falls", "ID"): Decimal("480"),
            ("Provo", "UT"): Decimal("490"),
            ("Salt Lake City", "UT"): Decimal("525"),
            ("Billings", "MT"): Decimal("550"),
            ("Ogden", "UT"): Decimal("590"),
            ("Great Falls", "MT"): Decimal("710"),
            ("Boise", "ID"): Decimal("830"),
            ("Missoula", "MT"): Decimal("830"),
        },
        "fallback_mileage_by_city_state": {
            ("Casper", "WY"): Decimal("280"),
            ("Fort Collins", "CO"): Decimal("65"),
            ("Grand Junction", "CO"): Decimal("245"),
            ("Laramie", "WY"): Decimal("130"),
            ("Pueblo", "CO"): Decimal("115"),
            ("Reno", "NV"): Decimal("1050"),
        },
        "accessorials": {
            "liftgate": Decimal("75"),
            "residential": Decimal("45"),
            "appointment": Decimal("50"),
            "inside delivery": Decimal("125"),
            "redelivery": Decimal("150"),
        },
    },
    "heartland": {
        "label": "Heartland Freight",
        "aliases": ["heartland freight", "heartland freight co.", "heartland"],
        "reserve_pct": Decimal("0.006"),
        "confidence_pct": Decimal("0.06"),
        "zone_rates": {
            "Zone 1": Decimal("320"),
            "Zone 2": Decimal("485"),
            "Zone 3": Decimal("610"),
            "Zone 4": Decimal("780"),
        },
        "zip_prefix_zones": [
            (640, 641, "Zone 1"),
            (660, 662, "Zone 1"),
            (663, 668, "Zone 2"),
            (669, 679, "Zone 2"),
            (630, 639, "Zone 2"),
            (650, 659, "Zone 2"),
            (500, 529, "Zone 2"),
            (680, 685, "Zone 2"),
            (600, 609, "Zone 3"),
            (610, 629, "Zone 3"),
            (530, 546, "Zone 3"),
            (550, 554, "Zone 3"),
            (547, 549, "Zone 4"),
            (555, 567, "Zone 4"),
            (686, 693, "Zone 4"),
        ],
        "shipment_discount_tiers": [
            {"min": 1, "max": 50, "discount_pct": Decimal("0")},
            {"min": 51, "max": 120, "discount_pct": Decimal("0.05")},
            {"min": 121, "max": 200, "discount_pct": Decimal("0.10")},
            {"min": 201, "max": None, "discount_pct": Decimal("0.15")},
        ],
        "accessorials": {
            "liftgate": Decimal("85"),
            "inside delivery": Decimal("135"),
            "appointment": Decimal("40"),
            "detention": Decimal("75"),
        },
    },
    "coastal": {
        "label": "Coastal Express",
        "aliases": ["coastal express", "coastal express llc", "coastal"],
        "reserve_pct": Decimal("0.009"),
        "confidence_pct": Decimal("0.085"),
        "regions": [
            {"label": "SoCal", "zip_min": 90000, "zip_max": 92899, "rate_per_lb": Decimal("0.48")},
            {"label": "NorCal", "zip_min": 93000, "zip_max": 96199, "rate_per_lb": Decimal("0.55")},
            {"label": "PNW", "zip_min": 97000, "zip_max": 99499, "rate_per_lb": Decimal("0.72")},
        ],
        "minimum_charge": Decimal("28"),
        "fuel_pct": Decimal("0.095"),
        "residential_tiers": [
            {"label": "Under 50 lbs", "min": Decimal("0"), "max": Decimal("49.99"), "fee": Decimal("12.50")},
            {"label": "50-500 lbs", "min": Decimal("50"), "max": Decimal("500"), "fee": Decimal("35")},
            {"label": "Over 500 lbs", "min": Decimal("500.01"), "max": None, "fee": Decimal("65")},
        ],
        "accessorials": {
            "liftgate": Decimal("90"),
            "inside delivery": Decimal("110"),
            "appointment": Decimal("55"),
            "saturday": Decimal("150"),
        },
    },
}


def normalize_carrier(value: str, configs: dict[str, CarrierConfig] | None = None) -> str:
    configs = configs or INITIAL_CARRIER_CONFIGS
    raw = value.strip().lower()
    for carrier_key, config in configs.items():
        aliases = config.get("aliases", [])
        if raw in aliases or any(alias in raw for alias in aliases):
            return carrier_key
    return "unknown"

