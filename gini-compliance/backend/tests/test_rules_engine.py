"""Tests de l'arbre de décision — chaque cause racine a son cas nominal."""
import pandas as pd
import pytest
from app.reconciliation import enrich_agreement, normalize
from app.rules_engine import diagnose_row
from app.domain import RootCause

BASE = {
    "Router Name": "TEST01", "Customer Name": "ACME", "Country": "France",
    "Router Status": "OL", "ST_TYPE": "WAN", "CESSATIONDATE": None,
    "Cat Except": None, "Provisioning IP admin Address": "10.0.0.1",
    "GINI Existence": "YES", "GINI Polling Status": "OK",
    "Gini Polling Compliance": "NOT COMPLIANT",
    "CIS existance": "YES", "CIS Service Status": "ACTIVE",
    "CIS global score": 1.0, "Marine Existence": "YES",
    "Marine Status": "ACTIVE", "Marine Global Score": 1.0,
    "SNOW existence": "YES", "SNOW status": "ACTIVE",
    "SNOW Global Score": 1.0, "ORA Global Score": 1.0,
    "FEDINV Global Score": 1.0,
}

def _row(**overrides):
    d = {**BASE, **overrides}
    df = enrich_agreement(normalize(pd.DataFrame([d])))
    return df.iloc[0]

@pytest.mark.parametrize("overrides,expected", [
    ({"Gini Polling Compliance": "COMPLIANT"}, RootCause.COMPLIANT),
    ({"Cat Except": "MIGRATION"}, RootCause.EXCEPTED),
    ({"GINI Existence": "NO"}, RootCause.NOT_MONITORED),
    ({"Provisioning IP admin Address": "999.1.1"}, RootCause.WRONG_IP),
    ({"Provisioning IP admin Address": None}, RootCause.WRONG_IP),
    ({"CESSATIONDATE": "2026-01-01"}, RootCause.STATUS_DESYNC),
    ({"CIS Service Status": "CEASED"}, RootCause.STATUS_DESYNC),
    ({"CIS global score": 0.0, "Marine Global Score": 0.0},
     RootCause.MULTI_SYSTEM_DESALIGNMENT),
    ({"GINI Polling Status": "KO"}, RootCause.SNMP_MISCONFIG),
    ({"Gini Polling Compliance": None}, RootCause.INSUFFICIENT_DATA),
    ({}, RootCause.UNKNOWN),  # non-compliant mais tout semble aligné
])
def test_root_causes(overrides, expected):
    assert diagnose_row(_row(**overrides)).cause == expected

def test_priority_exception_over_everything():
    r = _row(**{"Cat Except": "DESK", "GINI Existence": "NO"})
    assert diagnose_row(r).cause == RootCause.EXCEPTED


def test_exception_is_out_of_scope_even_when_compliant():
    r = _row(**{"Cat Except": "DESK", "Gini Polling Compliance": "COMPLIANT"})
    assert diagnose_row(r).cause == RootCause.EXCEPTED
    assert not r["in_kpi_scope"]
