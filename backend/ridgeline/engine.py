from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

from .carrier_configs import INITIAL_CARRIER_CONFIGS, CarrierConfig, normalize_carrier
from .models import AccrualRunResult, CarrierSummary, ChargeBreakdown, Shipment


CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


class RatingEngine:
    def __init__(self, configs: dict[str, CarrierConfig] | None = None):
        self.configs = configs or INITIAL_CARRIER_CONFIGS

    def run_accrual(self, shipments: list[Shipment], period: str) -> AccrualRunResult:
        context = {"heartland_shipment_count": 0}
        sorted_shipments = sorted(shipments, key=lambda row: (row.ship_date, row.shipment_id))
        shipment_results = [self.rate_shipment(shipment, context) for shipment in sorted_shipments]
        carrier_summaries = self._summarize(shipment_results)
        total = money(sum((row.total_charge for row in shipment_results), Decimal("0")))
        total_low = money(sum((row.confidence_low for row in carrier_summaries), Decimal("0")))
        total_high = money(sum((row.confidence_high for row in carrier_summaries), Decimal("0")))
        return AccrualRunResult(
            period=period,
            shipment_results=shipment_results,
            carrier_summaries=carrier_summaries,
            total_accrual=total,
            total_confidence_low=total_low,
            total_confidence_high=total_high,
            exceptions=[row for row in shipment_results if row.issues],
        )

    def rate_shipment(self, shipment: Shipment, context: dict[str, int]) -> ChargeBreakdown:
        carrier = normalize_carrier(shipment.carrier_raw, self.configs)
        if carrier == "peak":
            return self._rate_peak(shipment)
        if carrier == "heartland":
            return self._rate_heartland(shipment, context)
        if carrier == "coastal":
            return self._rate_coastal(shipment)
        return ChargeBreakdown(
            shipment_id=shipment.shipment_id,
            carrier="unknown",
            carrier_label=shipment.carrier_raw or "Unknown",
            base_charge=Decimal("0"),
            fuel_surcharge=Decimal("0"),
            accessorial_charge=Decimal("0"),
            reserve_charge=Decimal("0"),
            total_charge=Decimal("0"),
            rate_basis="Unpriced",
            confidence="Review",
            issues=[f"Unknown carrier: {shipment.carrier_raw}"],
        )

    def _rate_peak(self, shipment: Shipment) -> ChargeBreakdown:
        config = self.configs["peak"]
        issues: list[str] = []
        weight = shipment.weight_lbs
        if weight is None:
            weight = Decimal("0")
            issues.append("Missing weight; used under-500 Peak tier")

        tier = _find_weight_tier(config["weight_tiers"], weight)
        city_key = (shipment.destination_city, shipment.destination_state)
        miles = config["mileage_by_city_state"].get(city_key)
        mileage_source = "rate_card"
        if miles is None:
            miles = config["fallback_mileage_by_city_state"].get(city_key)
            mileage_source = "fallback"
            if miles is None:
                miles = Decimal("0")
                issues.append("Missing Peak mileage; base freight priced at zero pending review")
            else:
                issues.append("Destination mileage not in Peak rate card; used fallback mileage")

        raw_base = miles * tier["rate_per_mile"]
        base = max(raw_base, config["minimum_charge"])
        fuel = base * config["fuel_pct"]
        accessorial = self._accessorial_total("peak", shipment)
        reserve = (base + fuel + accessorial) * config["reserve_pct"]
        total = base + fuel + accessorial + reserve

        return self._breakdown(
            shipment=shipment,
            carrier="peak",
            base=base,
            fuel=fuel,
            accessorial=accessorial,
            reserve=reserve,
            rate_basis=f"{tier['label']} at ${tier['rate_per_mile']}/mile; {miles} miles; mileage={mileage_source}",
            issues=issues,
            details={"weight_tier": tier["label"], "miles": str(miles), "mileage_source": mileage_source},
        )

    def _rate_heartland(self, shipment: Shipment, context: dict[str, int]) -> ChargeBreakdown:
        config = self.configs["heartland"]
        issues: list[str] = []
        zone = _heartland_zone(config, shipment.destination_zip)
        if zone is None:
            zone = "Zone 2"
            issues.append("Destination ZIP prefix missing from Heartland zone table; defaulted to Zone 2")

        context["heartland_shipment_count"] += 1
        shipment_number = context["heartland_shipment_count"]
        discount_pct = _heartland_discount(config, shipment_number)
        zone_rate = config["zone_rates"][zone]
        base = zone_rate * (Decimal("1") - discount_pct)
        accessorial = self._accessorial_total("heartland", shipment)
        reserve = (base + accessorial) * config["reserve_pct"]
        total = base + accessorial + reserve

        if shipment.weight_lbs is None:
            issues.append("Missing weight; Heartland base still priced from zone rate")

        return self._breakdown(
            shipment=shipment,
            carrier="heartland",
            base=base,
            fuel=Decimal("0"),
            accessorial=accessorial,
            reserve=reserve,
            rate_basis=f"{zone} flat rate; shipment #{shipment_number} in quarter; {discount_pct:.0%} discount",
            issues=issues,
            details={"zone": zone, "shipment_number": shipment_number, "discount_pct": str(discount_pct)},
        )

    def _rate_coastal(self, shipment: Shipment) -> ChargeBreakdown:
        config = self.configs["coastal"]
        issues: list[str] = []
        region = _coastal_region(config, shipment.destination_zip)
        if region is None:
            region = config["regions"][1]
            issues.append("Destination ZIP outside Coastal ranges; defaulted to NorCal pending review")

        weight = shipment.weight_lbs
        if weight is None:
            weight = Decimal("0")
            issues.append("Missing weight; Coastal per-pound base priced at minimum pending review")

        raw_base = weight * region["rate_per_lb"]
        base = max(raw_base, config["minimum_charge"])
        fuel = base * config["fuel_pct"]
        accessorial = self._accessorial_total("coastal", shipment)
        residential_fee = self._coastal_residential_fee(shipment, weight)
        accessorial += residential_fee
        reserve = (base + fuel + accessorial) * config["reserve_pct"]
        total = base + fuel + accessorial + reserve

        return self._breakdown(
            shipment=shipment,
            carrier="coastal",
            base=base,
            fuel=fuel,
            accessorial=accessorial,
            reserve=reserve,
            rate_basis=f"{region['label']} at ${region['rate_per_lb']}/lb; base minimum ${config['minimum_charge']}",
            issues=issues,
            details={"region": region["label"], "residential_fee": str(residential_fee)},
        )

    def _breakdown(
        self,
        shipment: Shipment,
        carrier: str,
        base: Decimal,
        fuel: Decimal,
        accessorial: Decimal,
        reserve: Decimal,
        rate_basis: str,
        issues: list[str],
        details: dict[str, object],
    ) -> ChargeBreakdown:
        total = money(base + fuel + accessorial + reserve)
        confidence = "Review" if issues else "Ready"
        config = self.configs[carrier]
        return ChargeBreakdown(
            shipment_id=shipment.shipment_id,
            carrier=carrier,
            carrier_label=config["label"],
            base_charge=money(base),
            fuel_surcharge=money(fuel),
            accessorial_charge=money(accessorial),
            reserve_charge=money(reserve),
            total_charge=total,
            rate_basis=rate_basis,
            confidence=confidence,
            issues=issues,
            details=details,
        )

    def _accessorial_total(self, carrier: str, shipment: Shipment) -> Decimal:
        config = self.configs[carrier]
        text = shipment.special_handling.lower()
        total = Decimal("0")

        for key, fee in config["accessorials"].items():
            if key == "residential":
                if shipment.residential or "residential" in text:
                    total += fee
                continue
            if key in text:
                total += fee
        return total

    def _coastal_residential_fee(self, shipment: Shipment, weight: Decimal) -> Decimal:
        if not shipment.residential and "residential" not in shipment.special_handling.lower():
            return Decimal("0")
        for tier in self.configs["coastal"]["residential_tiers"]:
            max_weight = tier["max"]
            if weight >= tier["min"] and (max_weight is None or weight <= max_weight):
                return tier["fee"]
        return Decimal("0")

    def _summarize(self, rows: list[ChargeBreakdown]) -> list[CarrierSummary]:
        grouped: dict[str, list[ChargeBreakdown]] = defaultdict(list)
        for row in rows:
            grouped[row.carrier].append(row)

        summaries: list[CarrierSummary] = []
        for carrier, carrier_rows in sorted(grouped.items()):
            if carrier == "unknown":
                confidence_pct = Decimal("0.25")
                label = "Unknown"
            else:
                confidence_pct = self.configs[carrier]["confidence_pct"]
                label = self.configs[carrier]["label"]
            total = money(sum((row.total_charge for row in carrier_rows), Decimal("0")))
            band = money(total * confidence_pct)
            summaries.append(
                CarrierSummary(
                    carrier=carrier,
                    carrier_label=label,
                    shipments=len(carrier_rows),
                    base_charge=money(sum((row.base_charge for row in carrier_rows), Decimal("0"))),
                    fuel_surcharge=money(sum((row.fuel_surcharge for row in carrier_rows), Decimal("0"))),
                    accessorial_charge=money(sum((row.accessorial_charge for row in carrier_rows), Decimal("0"))),
                    reserve_charge=money(sum((row.reserve_charge for row in carrier_rows), Decimal("0"))),
                    total_charge=total,
                    confidence_low=money(total - band),
                    confidence_high=money(total + band),
                    issue_count=sum(len(row.issues) for row in carrier_rows),
                )
            )
        return summaries


def _find_weight_tier(tiers: list[dict[str, object]], weight: Decimal) -> dict[str, object]:
    for tier in tiers:
        max_weight = tier["max"]
        if weight >= tier["min"] and (max_weight is None or weight <= max_weight):
            return tier
    return tiers[-1]


def _heartland_zone(config: CarrierConfig, destination_zip: str) -> str | None:
    prefix = int(destination_zip[:3])
    for min_prefix, max_prefix, zone in config["zip_prefix_zones"]:
        if min_prefix <= prefix <= max_prefix:
            return zone
    return None


def _heartland_discount(config: CarrierConfig, shipment_number: int) -> Decimal:
    for tier in config["shipment_discount_tiers"]:
        max_count = tier["max"]
        if shipment_number >= tier["min"] and (max_count is None or shipment_number <= max_count):
            return tier["discount_pct"]
    return Decimal("0")


def _coastal_region(config: CarrierConfig, destination_zip: str) -> dict[str, object] | None:
    zip_code = int(destination_zip[:5])
    for region in config["regions"]:
        if region["zip_min"] <= zip_code <= region["zip_max"]:
            return region
    return None

