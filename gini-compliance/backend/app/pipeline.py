"""
Orchestration du pipeline hybride 3 étages :
  règles déterministes → Isolation Forest (résidu) → agent (investigation).
Produit un DataFrame de verdicts + KPIs, et des exports CSV pour Power BI.
"""
from __future__ import annotations
import os
import pandas as pd
from .domain import RootCause, Stage
from .reconciliation import enrich_agreement, load_inventory
from .rules_engine import diagnose
from .residual_ml import ResidualScorer
from .recommender import investigate_unknown


def run(inventory_path: str, output_dir: str = "outputs",
        investigate_top_k: int = 20) -> dict:
    os.makedirs(output_dir, exist_ok=True)

    # Ingestion + réconciliation
    df = enrich_agreement(load_inventory(inventory_path))

    # Étage 1 — règles
    verdicts = diagnose(df)

    # Étage 2 — IF sur le résidu uniquement
    unknown_idx = [i for i, v in zip(df.index, verdicts)
                   if v.cause == RootCause.UNKNOWN]
    if unknown_idx:
        scores = ResidualScorer().fit_score(df.loc[unknown_idx])
        pos = {idx: k for k, idx in enumerate(df.index)}
        for idx in unknown_idx:
            verdicts[pos[idx]].anomaly_score = float(scores.loc[idx])
            verdicts[pos[idx]].stage = Stage.RESIDUAL_ML

        # Étage 3 — investigation agent sur les K résidus les plus atypiques
        top = sorted(unknown_idx, key=lambda i: -scores.loc[i])[:investigate_top_k]
        for idx in top:
            verdicts[pos[idx]] = investigate_unknown(df.loc[idx], verdicts[pos[idx]])

    vdf = pd.DataFrame([v.to_dict() for v in verdicts])
    vdf["evidence"] = vdf["evidence"].map(lambda e: " ; ".join(e))
    out = df.reset_index(drop=True).join(
        vdf.drop(columns=["router_name"]).reset_index(drop=True)
    )

    # KPIs — le KPI "actionnable" exclut les exceptions du dénominateur
    total = len(out)
    n_compliant = int((out["cause"] == RootCause.COMPLIANT.value).sum())
    n_excepted = int((out["cause"] == RootCause.EXCEPTED.value).sum())
    scope = max(total - n_excepted, 1)
    breakdown = (
        out.loc[~out["cause"].isin(
            [RootCause.COMPLIANT.value, RootCause.EXCEPTED.value]
        ), "cause"].value_counts().to_dict()
    )
    kpi = {
        "total_devices": total,
        "compliant": n_compliant,
        "excepted": n_excepted,
        "compliance_rate_raw": round(n_compliant / max(total, 1), 4),
        "compliance_rate_scope": round(n_compliant / scope, 4),
        "target": 0.95,
        "non_compliance_breakdown": breakdown,
        "rules_coverage": round(
            1 - (out["cause"] == RootCause.UNKNOWN.value).sum()
            / max(total - n_compliant - n_excepted, 1), 4),
    }

    out.to_csv(f"{output_dir}/diagnostics.csv", index=False)
    plan = out[~out["cause"].isin(
        [RootCause.COMPLIANT.value, RootCause.EXCEPTED.value])]
    plan[["router_name", "customer", "country", "cause", "confidence",
          "stage", "anomaly_score", "evidence", "recommendation"]] \
        .sort_values(["cause", "anomaly_score"], ascending=[True, False]) \
        .to_csv(f"{output_dir}/action_plan.csv", index=False)

    return {"kpi": kpi, "diagnostics": out}
