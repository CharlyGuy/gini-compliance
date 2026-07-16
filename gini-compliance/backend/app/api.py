"""
API REST (FastAPI) — expose le pipeline aux interfaces (front Fable, Power BI).
Lancement : uvicorn app.api:app --reload --port 8000
"""
from __future__ import annotations
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .pipeline import run

INVENTORY = os.getenv("GINI_INVENTORY", "data/final_match_1000.xlsx")

app = FastAPI(title="GINI Compliance Engine", version="1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"],
    allow_methods=["*"], allow_headers=["*"],
)

_state: dict = {}


def _ensure_run():
    if not _state:
        _state.update(run(INVENTORY))


@app.get("/api/summary")
def summary():
    _ensure_run()
    return _state["kpi"]


@app.get("/api/devices")
def devices(cause: str | None = None, limit: int = 200):
    _ensure_run()
    df = _state["diagnostics"]
    if cause:
        df = df[df["cause"] == cause.upper()]
    cols = ["router_name", "customer", "country", "cause",
            "confidence", "stage", "anomaly_score"]
    return df[cols].fillna("").head(limit).to_dict(orient="records")


@app.get("/api/devices/{router_name}")
def device(router_name: str):
    _ensure_run()
    df = _state["diagnostics"]
    hit = df[df["router_name"] == router_name]
    if hit.empty:
        raise HTTPException(404, f"Device {router_name} inconnu")
    return hit.iloc[0].fillna("").to_dict()


@app.post("/api/rerun")
def rerun():
    _state.clear()
    _ensure_run()
    return {"status": "ok", "kpi": _state["kpi"]}
