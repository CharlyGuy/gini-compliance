import pandas as pd
import pytest

from app.pipeline import run
from app.reconciliation import InventorySchemaError, normalize
from tests.test_rules_engine import BASE


def test_missing_required_column_fails_fast():
    incomplete = pd.DataFrame([{"Router Name": "R1"}])
    with pytest.raises(InventorySchemaError, match="Missing required inventory columns"):
        normalize(incomplete)


def test_duplicate_router_names_receive_unique_device_ids():
    rows = [BASE, {**BASE, "Customer Name": "OTHER"}]
    normalized = normalize(pd.DataFrame(rows))
    assert normalized["device_id"].tolist() == ["TEST01::1", "TEST01::2"]


def test_kpi_scope_is_independent_from_diagnosis(tmp_path):
    rows = [
        {**BASE, "Router Name": "OK", "Gini Polling Compliance": "COMPLIANT"},
        {
            **BASE,
            "Router Name": "EXCLUDED_OK",
            "Gini Polling Compliance": "COMPLIANT",
            "Cat Except": "MIGRATION",
        },
        {**BASE, "Router Name": "KO", "GINI Polling Status": "KO"},
    ]
    inventory = tmp_path / "inventory.csv"
    outputs = tmp_path / "outputs"
    pd.DataFrame(rows).to_csv(inventory, index=False)

    result = run(str(inventory), str(outputs))
    kpi = result["kpi"]

    assert kpi["total_devices"] == 3
    assert kpi["devices_in_scope"] == 2
    assert kpi["excepted"] == 1
    assert kpi["compliant"] == 1
    assert kpi["compliance_rate_scope"] == 0.5
    assert (outputs / "diagnostics.csv").exists()
    assert (outputs / "action_plan.csv").exists()
