from __future__ import annotations

import unittest
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

from ridgeline.carrier_configs import normalize_carrier
from ridgeline.backtest import backtest_invoice_month, build_invoice_month_fixture, carrier_calibrated_backtest
from ridgeline.engine import RatingEngine
from ridgeline.parsers import load_denise_baselines, load_invoice_lines, load_shipments


RAW_DATA_DIR = Path(__file__).resolve().parents[3] / "plan" / "raw_data"


class ParserTests(unittest.TestCase):
    def test_raw_csv_counts(self) -> None:
        self.assertEqual(len(load_shipments(RAW_DATA_DIR / "shipments_apr2026.csv")), 161)
        self.assertEqual(len(load_invoice_lines(RAW_DATA_DIR / "freight_invoices_oct2025_mar2026_v2.csv")), 811)
        self.assertEqual(len(load_denise_baselines(RAW_DATA_DIR / "denise_accruals_v2.csv")), 18)

    def test_carrier_aliases_normalize(self) -> None:
        self.assertEqual(normalize_carrier("PEAK LOG"), "peak")
        self.assertEqual(normalize_carrier("Heartland Freight Co."), "heartland")
        self.assertEqual(normalize_carrier("COASTAL"), "coastal")


class RatingEngineTests(unittest.TestCase):
    def test_april_shipments_are_priced_by_carrier(self) -> None:
        shipments = load_shipments(RAW_DATA_DIR / "shipments_apr2026.csv")
        result = RatingEngine().run_accrual(shipments, "April 2026")
        counts = {row.carrier: row.shipments for row in result.carrier_summaries}
        self.assertEqual(counts["peak"], 41)
        self.assertEqual(counts["heartland"], 65)
        self.assertEqual(counts["coastal"], 55)
        self.assertGreater(result.total_accrual, Decimal("0"))
        self.assertGreater(len(result.exceptions), 0)

    def test_heartland_discount_crosses_after_fifty_shipments(self) -> None:
        shipments = load_shipments(RAW_DATA_DIR / "shipments_apr2026.csv")
        result = RatingEngine().run_accrual(shipments, "April 2026")
        heartland = [row for row in result.shipment_results if row.carrier == "heartland"]
        discounts = Counter(row.details.get("discount_pct") for row in heartland)
        self.assertGreater(discounts["0"], 0)
        self.assertGreater(discounts["0.05"], 0)

    def test_latest_historical_month_known_answer_fixture(self) -> None:
        invoices = load_invoice_lines(RAW_DATA_DIR / "freight_invoices_oct2025_mar2026_v2.csv")
        march = [row for row in invoices if row.service_month == "March 2026"]
        totals: dict[str, Decimal] = defaultdict(Decimal)
        for line in march:
            totals[line.carrier] += line.total_charge

        self.assertEqual(len(march), 150)
        self.assertEqual(totals["Peak Logistics"].quantize(Decimal("0.01")), Decimal("34216.86"))
        self.assertEqual(totals["Heartland Freight"].quantize(Decimal("0.01")), Decimal("33200.00"))
        self.assertEqual(totals["Coastal Express"].quantize(Decimal("0.01")), Decimal("26300.00"))

    def test_march_backtest_builds_shipment_like_fixture(self) -> None:
        invoices = load_invoice_lines(RAW_DATA_DIR / "freight_invoices_oct2025_mar2026_v2.csv")
        shipments, actuals = build_invoice_month_fixture(invoices, "March 2026")
        self.assertEqual(len(shipments), 150)
        self.assertEqual(actuals["Peak Logistics"].quantize(Decimal("0.01")), Decimal("34216.86"))
        self.assertTrue(any(shipment.residential for shipment in shipments))

    def test_march_backtest_reports_accuracy(self) -> None:
        result = backtest_invoice_month(RAW_DATA_DIR / "freight_invoices_oct2025_mar2026_v2.csv", "March 2026")
        self.assertEqual(result["shipments"], 150)
        self.assertEqual(result["actual_total"], Decimal("93716.86"))
        self.assertIn("carrier_rows", result)

    def test_march_calibrated_backtest_improves_raw_total_variance(self) -> None:
        invoice_file = RAW_DATA_DIR / "freight_invoices_oct2025_mar2026_v2.csv"
        raw = backtest_invoice_month(invoice_file, "March 2026")
        calibrated = carrier_calibrated_backtest(
            invoice_file,
            "March 2026",
            ["October 2025", "November 2025", "December 2025", "January 2026", "February 2026"],
        )
        self.assertLess(abs(calibrated["variance"]), abs(raw["variance"]))


if __name__ == "__main__":
    unittest.main()
