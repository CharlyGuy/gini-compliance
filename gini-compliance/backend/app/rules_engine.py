"""
Étage 1 — Arbre de décision déterministe.
Chaque règle est un fait vérifiable, documenté, auditable.
Ordre = priorité métier (validée avec les équipes CSM / réunions projet).
Couverture attendue : ~90% des devices non-compliant.
"""
from __future__ import annotations
import pandas as pd
from .domain import PLAYBOOKS, RootCause, Stage, Verdict


def diagnose_row(r: pd.Series) -> Verdict:
    name = r["router_name"]

    def v(cause: RootCause, evidence: list[str]) -> Verdict:
        return Verdict(
            router_name=name, cause=cause, confidence="HIGH",
            stage=Stage.RULES, evidence=evidence,
            recommendation=PLAYBOOKS[cause],
        )

    # Scope is independent from compliance: exceptions always stay outside KPI.
    if r["is_excepted"]:
        return v(RootCause.EXCEPTED, [f"cat_except = {r['cat_except']}"])

    # 0. Compliant → rien à faire
    if r["is_compliant"]:
        return v(RootCause.COMPLIANT, ["gini_compliance = compliant"])

    if r["data_quality_issues"]:
        return v(RootCause.INSUFFICIENT_DATA, list(r["data_quality_issues"]))

    # 2. Absent de l'outil de monitoring
    if not r["gini_present"]:
        return v(RootCause.NOT_MONITORED,
                 [f"gini_existence = {r['gini_existence']}"])

    # 3. IP admin absente / malformée (saisie manuelle défaillante)
    if not r["ip_valid"]:
        return v(RootCause.WRONG_IP,
                 [f"admin_ip = '{r['admin_ip']}' (absente ou invalide)"])

    # 4. Désynchronisation de statut commercial vs terrain
    #    a) cessation client enregistrée mais device toujours attendu actif
    #    b) statut routeur actif mais CIS/Marine en statut incompatible
    if r["is_ceased"] and r["router_active"]:
        return v(RootCause.STATUS_DESYNC,
                 [f"cessation_date = {r['cessation_date']}",
                  f"router_status = {r['router_status']} (attendu actif)"])
    from .domain import norm
    cis_st, marine_st = norm(r["cis_service_status"]), norm(r["marine_status"])
    inactive = {"CEASED", "TERMINATED", "CANCELLED", "INACTIVE", "STOPPED", "DECOMMISSIONED"}
    if r["router_active"] and (cis_st in inactive or marine_st in inactive):
        return v(RootCause.STATUS_DESYNC,
                 [f"router_status actif mais CIS='{cis_st}' / Marine='{marine_st}'"])

    # 5. Désalignement multi-systèmes (≥2 référentiels en désaccord)
    if int(r["n_systems_disagree"]) >= 2:
        return v(RootCause.MULTI_SYSTEM_DESALIGNMENT,
                 [f"{int(r['n_systems_disagree'])} systèmes avec score global < 1 "
                  f"(CIS/Marine/SNOW/ORA/FEDINV)"])

    # 6. Tout est aligné, IP valide, device monitoré… mais polling KO → SNMP
    if not r["polling_ok"]:
        return v(RootCause.SNMP_MISCONFIG,
                 [f"gini_polling_status = {r['gini_polling_status']} "
                  f"malgré IP valide, présence GINI et statuts alignés"])

    # 7. Résidu inexpliqué → étages 2 et 3
    return Verdict(
        router_name=name, cause=RootCause.UNKNOWN, confidence="REVIEW",
        stage=Stage.RULES,
        evidence=["Aucune règle déclenchée : cas non couvert"],
        recommendation=PLAYBOOKS[RootCause.UNKNOWN],
    )


def diagnose(df: pd.DataFrame) -> list[Verdict]:
    return [diagnose_row(r) for _, r in df.iterrows()]
