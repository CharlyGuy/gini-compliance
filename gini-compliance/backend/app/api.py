"""
API REST (FastAPI) — expose le pipeline aux interfaces (front Fable, Power BI).
Lancement : uvicorn app.api:app --reload --port 8000
"""
from __future__ import annotations
import os
import secrets
from threading import RLock
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from .domain import RootCause
from .pipeline import run

INVENTORY = os.getenv("GINI_INVENTORY", "data/final_match_1000.xlsx")
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("GINI_CORS_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
ADMIN_TOKEN = os.getenv("GINI_ADMIN_TOKEN")

app = FastAPI(title="GINI Compliance Engine", version="1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Admin-Token"],
)

_state: dict | None = None
_state_lock = RLock()


def _get_state() -> dict:
    global _state
    with _state_lock:
        if _state is None:
            _state = run(INVENTORY)
        return _state


@app.get("/api/summary")
def summary():
    return _get_state()["kpi"]


@app.get("/api/devices")
def devices(
    cause: RootCause | None = None,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    df = _get_state()["diagnostics"]
    if cause:
        df = df[df["cause"] == cause.value]
    cols = ["device_id", "router_name", "customer", "country", "cause",
            "confidence", "stage", "anomaly_score"]
    return df[cols].fillna("").iloc[offset:offset + limit].to_dict(orient="records")


@app.get("/api/devices/{device_id}")
def device(device_id: str):
    df = _get_state()["diagnostics"]
    hit = df[df["device_id"] == device_id]
    if hit.empty:
        raise HTTPException(404, f"Device {device_id} inconnu")
    return hit.iloc[0].fillna("").to_dict()


@app.post("/api/rerun")
def rerun(x_admin_token: str | None = Header(default=None)):
    global _state
    if not ADMIN_TOKEN:
        raise HTTPException(503, "Rerun is disabled: GINI_ADMIN_TOKEN is not configured")
    if not x_admin_token or not secrets.compare_digest(x_admin_token, ADMIN_TOKEN):
        raise HTTPException(401, "Invalid admin token")
    with _state_lock:
        _state = run(INVENTORY)
        kpi = _state["kpi"]
    return {"status": "ok", "kpi": kpi}


@app.get("/api/health")
def health():
    with _state_lock:
        return {"status": "ok", "inventory_loaded": _state is not None}
