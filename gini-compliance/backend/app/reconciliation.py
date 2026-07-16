"""
Réconciliation cross-système.
Prend l'extract consolidé (final_match_*.xlsx / classification_report.csv,
schéma réel Orange Business) et produit une vue normalisée par device avec
l'état de chaque système de référence + indicateurs d'accord/désaccord.
"""
from __future__ import annotations
import pandas as pd
from .domain import norm, is_valid_ip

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
    for canon, candidates in CANONICAL.items():
        col = next(
            (lower_map[c.lower()] for c in candidates if c.lower() in lower_map),
            None,
        )
        out[canon] = df[col] if col is not None else pd.NA
    for c in SCORE_COLS:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out["router_name"] = out["router_name"].astype(str).str.strip()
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
    # nb de systèmes de référence en désaccord (score < 1 ⇒ système non aligné)
    df["n_systems_disagree"] = (df[SCORE_COLS].fillna(1.0) < 1.0).sum(axis=1)
    return df
