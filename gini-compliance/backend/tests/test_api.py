import pandas as pd
import pytest
from fastapi import HTTPException

from app import api


def _diagnostics():
    return pd.DataFrame([
        {
            "device_id": "R::1", "router_name": "R", "customer": "A",
            "country": "FR", "cause": "WRONG_IP", "confidence": "HIGH",
            "stage": "rules", "anomaly_score": None,
        },
        {
            "device_id": "R::2", "router_name": "R", "customer": "B",
            "country": "FR", "cause": "SNMP_MISCONFIG", "confidence": "HIGH",
            "stage": "rules", "anomaly_score": None,
        },
    ])


def test_device_detail_uses_unique_device_id(monkeypatch):
    monkeypatch.setattr(api, "_state", {"diagnostics": _diagnostics(), "kpi": {}})
    detail = api.device("R::2")
    assert detail["customer"] == "B"


def test_device_pagination(monkeypatch):
    monkeypatch.setattr(api, "_state", {"diagnostics": _diagnostics(), "kpi": {}})
    records = api.devices(cause=None, limit=1, offset=1)
    assert [record["device_id"] for record in records] == ["R::2"]


def test_rerun_is_disabled_without_admin_token(monkeypatch):
    monkeypatch.setattr(api, "ADMIN_TOKEN", None)
    with pytest.raises(HTTPException) as error:
        api.rerun(x_admin_token=None)
    assert error.value.status_code == 503
