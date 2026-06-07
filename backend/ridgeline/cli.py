from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backtest import backtest_invoice_month, carrier_calibrated_backtest, result_as_plain_dict, write_march_fixture


DEFAULT_RAW_DATA = Path(__file__).resolve().parents[3] / "plan" / "raw_data"
DEFAULT_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def main() -> None:
    parser = argparse.ArgumentParser(prog="ridgeline")
    subcommands = parser.add_subparsers(dest="command", required=True)

    fixture = subcommands.add_parser("create-march-fixture")
    fixture.add_argument("--invoice-file", type=Path, default=DEFAULT_RAW_DATA / "freight_invoices_oct2025_mar2026_v2.csv")
    fixture.add_argument("--output-dir", type=Path, default=DEFAULT_FIXTURE_DIR)

    backtest = subcommands.add_parser("backtest-march")
    backtest.add_argument("--invoice-file", type=Path, default=DEFAULT_RAW_DATA / "freight_invoices_oct2025_mar2026_v2.csv")
    backtest.add_argument("--calibrated", action="store_true")

    args = parser.parse_args()

    if args.command == "create-march-fixture":
        shipments_path, actuals_path = write_march_fixture(args.invoice_file, args.output_dir)
        print(json.dumps({"shipments": str(shipments_path), "actuals": str(actuals_path)}, indent=2))
        return

    if args.command == "backtest-march":
        if args.calibrated:
            result = carrier_calibrated_backtest(
                args.invoice_file,
                "March 2026",
                ["October 2025", "November 2025", "December 2025", "January 2026", "February 2026"],
            )
        else:
            result = backtest_invoice_month(args.invoice_file, "March 2026")
        print(json.dumps(result_as_plain_dict(result), indent=2))


if __name__ == "__main__":
    main()
