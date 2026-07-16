"""
Réconciliation cross-système.
Prend l'extract consolidé (final_match_*.xlsx / classification_report.csv,
schéma réel Orange Business) et produit une vue normalisée par device avec
l'état de chaque système de référence + indicateurs d'accord/désaccord.
"""
from __future__ import annotations
import pandas as pd
from .domain import norm, is_valid_ip


class InventorySchemaError(ValueError):
    """Raised when an extract cannot support a reliable diagnosis."""

# Mapping schéma réel → schéma canonique (tolérant aux variantes de casse)
CANONICAL = {
    "router_name": ["Router Name", "router_name", "Routeur"],
    "customer": ["Customer Name", "customer", "Client"],
    "country": ["Country", "country", "Pays"],
    "router_status": ["Router Status", "router_status"],
    "st_type": ["ST_TYPE", "st_type"],
    "cessation_date": ["CESSATIONDATE", "cessation_date"],
    "cat_except": ["Cat Except", "cat_except"],
    "admin_ip": ["Provisioning IP admin Address", "admin_ip"],
    "gini_existence": ["GINI Existence", "gini_existence"],
    "gini_polling_status": ["GINI Polling Status", "gini_polling_status"],
    "gini_compliance": ["Gini Polling Compliance", "gini_compliance"],
    "cis_existence": ["CIS existance", "CIS Existence", "cis_existence"],
    "cis_service_status": ["CIS Service Status", "cis_service_status"],
    "cis_global_score": ["CIS global score", "cis_global_score"],
    "marine_existence": ["Marine Existence", "marine_existence"],
    "marine_status": ["Marine Status", "marine_status"],
    "marine_global_score": ["Marine Global Score", "marine_global_score"],
    "snow_existence": ["SNOW existence", "snow_existence"],
    "snow_status": ["SNOW status", "snow_status"],
    "snow_global_score": ["SNOW Global Score", "snow_global_score"],
    "ora_global_score": ["ORA Global Score", "ora_global_score"],
    "fedinv_global_score": ["FEDINV Global Score", "fedinv_global_score"],
}

SCORE_COLS = [
    "cis_global_score", "marine_global_score", "snow_global_score",
    "ora_global_score", "fedinv_global_score",
]

REQUIRED_COLUMNS = {
    "router_name", "cat_except", "admin_ip", "gini_existence",
    "gini_polling_status", "gini_compliance",
}


def load_inventory(path: str) -> pd.DataFrame:
    if path.endswith((".xlsx", ".xls")):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)
    return normalize(df)


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Renomme vers le schéma canonique ; les colonnes absentes deviennent NA."""
    lower_map = {c.lower().strip(): c for c in df.columns}
    out = pd.DataFrame(index=df.index)
    missing_columns: list[str] = []
    for canon, candidates in CANONICAL.items():
        col = next(
            (lower_map[c.lower()] for c in candidates if c.lower() in lower_map),
            None,
        )
        if col is None and canon in REQUIRED_COLUMNS:
            missing_columns.append(canon)
        out[canon] = df[col] if col is not None else pd.NA
    if missing_columns:
        raise InventorySchemaError(
            "Missing required inventory columns: " + ", ".join(sorted(missing_columns))
        )
    for c in SCORE_COLS:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out["router_name"] = out["router_name"].fillna("").astype(str).str.strip()
    occurrence = out.groupby("router_name", dropna=False).cumcount() + 1
    duplicate = out["router_name"].duplicated(keep=False)
    out["device_id"] = out["router_name"]
    out.loc[duplicate, "device_id"] = (
        out.loc[duplicate, "router_name"] + "::" + occurrence[duplicate].astype(str)
    )
    return out


def enrich_agreement(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les signaux de (dés)accord inter-systèmes utilisés par l'étage 1."""
    df = df.copy()
    df["ip_valid"] = df["admin_ip"].map(is_valid_ip)
    df["is_ceased"] = df["cessation_date"].map(lambda v: norm(v) != "")
    df["router_active"] = df["router_status"].map(
        lambda v: norm(v) in {"OL", "ACTIVE", "IN SERVICE", "INSTALLED", "OPERATIONAL"}
    )
    df["gini_present"] = df["gini_existence"].map(lambda v: norm(v) in {"YES", "Y", "OK", "TRUE", "1"})
    df["polling_ok"] = df["gini_polling_status"].map(
        lambda v: norm(v) in {"OK", "UP", "REACHABLE", "COMPLIANT", "SUCCESS"}
    )
    df["is_compliant"] = df["gini_compliance"].map(
        lambda v: norm(v) in {"COMPLIANT", "YES", "OK", "TRUE", "1"}
    )
    df["is_excepted"] = df["cat_except"].map(lambda v: norm(v) != "")
    df["in_kpi_scope"] = ~df["is_excepted"]
    df["exclusion_reason"] = df["cat_except"].where(df["is_excepted"], "")
    df["n_systems_observed"] = df[SCORE_COLS].notna().sum(axis=1)
    df["n_systems_disagree"] = (df[SCORE_COLS] < 1.0).sum(axis=1)
    df["data_quality_issues"] = df.apply(_data_quality_issues, axis=1)
    return df


def _data_quality_issues(row: pd.Series) -> list[str]:
    issues: list[str] = []
    if not norm(row["router_name"]):
        issues.append("router_name missing")
    if not norm(row["gini_compliance"]):
        issues.append("gini_compliance missing")
    if not norm(row["gini_existence"]):
        issues.append("gini_existence missing")
    if int(row["n_systems_observed"]) < len(SCORE_COLS):
        issues.append(
            f"only {int(row['n_systems_observed'])}/{len(SCORE_COLS)} system scores observed"
        )
    return issues
