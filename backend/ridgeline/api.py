from __future__ import annotations

import os
from pathlib import Path

try:
    from fastapi import FastAPI, HTTPException
except ImportError:  # pragma: no cover - lets core tests run without FastAPI installed.
    FastAPI = None
    HTTPException = Exception

from .engine import RatingEngine
from .exports import carrier_summary_csv, shipment_detail_csv
from .parsers import load_shipments


RAW_DATA_DIR = Path(
    os.environ.get("RAW_DATA_DIR", Path(__file__).resolve().parents[3] / "plan" / "raw_data")
)


if FastAPI is not None:
    from fastapi.middleware.cors import CORSMiddleware

    app = FastAPI(title="Ridgeline Freight Accrual API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}


    @app.post("/uploads")
    def upload_placeholder() -> dict[str, str]:
        return {
            "status": "planned",
            "message": "Upload persistence will store raw files, parsed rows, and validation results.",
        }


    @app.get("/uploads/{upload_id}")
    def upload_status(upload_id: str) -> dict[str, str]:
        return {"upload_id": upload_id, "status": "planned"}


    @app.post("/carrier-configs/draft")
    def draft_carrier_config() -> dict[str, str]:
        return {
            "status": "planned",
            "message": "OpenAI Responses API will draft typed configs from uploaded rate cards.",
        }


    @app.post("/carrier-configs/{config_id}/approve")
    def approve_carrier_config(config_id: str) -> dict[str, str]:
        return {"config_id": config_id, "status": "planned"}


    @app.post("/accrual-runs")
    def run_demo_accrual() -> dict[str, object]:
        shipments_path = RAW_DATA_DIR / "shipments_apr2026.csv"
        if not shipments_path.exists():
            raise HTTPException(status_code=404, detail="Demo shipment file not found")

        result = RatingEngine().run_accrual(load_shipments(shipments_path), "April 2026")
        return {
            "period": result.period,
            "total_accrual": str(result.total_accrual),
            "confidence_low": str(result.total_confidence_low),
            "confidence_high": str(result.total_confidence_high),
            "exceptions": len(result.exceptions),
            "carrier_summaries": [
                {
                    "carrier": row.carrier_label,
                    "shipments": row.shipments,
                    "total_charge": str(row.total_charge),
                    "issue_count": row.issue_count,
                }
                for row in result.carrier_summaries
            ],
        }


    @app.get("/accrual-runs/{run_id}")
    def accrual_run(run_id: str) -> dict[str, object]:
        if run_id != "demo-april-2026":
            raise HTTPException(status_code=404, detail="Only the demo run is available in this first slice")
        return run_demo_accrual()


    @app.post("/reconciliations")
    def reconciliation_placeholder() -> dict[str, str]:
        return {"status": "planned", "message": "Invoice reconciliation will compare actuals to accrual runs."}


    @app.get("/exports/{export_id}")
    def export_demo(export_id: str) -> str:
        shipments_path = RAW_DATA_DIR / "shipments_apr2026.csv"
        result = RatingEngine().run_accrual(load_shipments(shipments_path), "April 2026")
        if export_id == "demo-shipment-detail":
            return shipment_detail_csv(result)
        if export_id == "demo-carrier-summary":
            return carrier_summary_csv(result)
        raise HTTPException(status_code=404, detail="Unknown demo export")
