"""
Domaine GINI Polling Compliance — source de vérité unique.
Toute cause racine, tout playbook, toute règle de périmètre KPI vit ici.
Principe : la non-compliance est un FAIT vérifiable, pas une prédiction.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
import re


class RootCause(str, Enum):
    EXCEPTED = "EXCEPTED"                        # exception légitime (Cat Except) — hors périmètre KPI
    NOT_MONITORED = "NOT_MONITORED"              # device absent de GINI / outil de monitoring
    WRONG_IP = "WRONG_IP"                        # admin/management IP absente, malformée ou incohérente
    STATUS_DESYNC = "STATUS_DESYNC"              # statut commercial vs réalité terrain (cessation, down)
    SNMP_MISCONFIG = "SNMP_MISCONFIG"            # device présent, IP ok, statuts alignés, polling KO
    MULTI_SYSTEM_DESALIGNMENT = "MULTI_DESALIGN" # ≥2 systèmes de référence en désaccord
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"      # extract incomplete: diagnosis is unsafe
    UNKNOWN = "UNKNOWN"                          # résidu → étage 2 (IF) puis étage 3 (agent)
    COMPLIANT = "COMPLIANT"


class Stage(str, Enum):
    RULES = "rules"          # étage 1 — déterministe
    RESIDUAL_ML = "ml"       # étage 2 — Isolation Forest sur résidu
    AGENT = "agent"          # étage 3 — investigation LLM


@dataclass
class Verdict:
    router_name: str
    cause: RootCause
    confidence: str                 # HIGH (règle) / MEDIUM (ML) / REVIEW (agent)
    stage: Stage
    evidence: list[str] = field(default_factory=list)
    recommendation: str = ""
    anomaly_score: float | None = None

    def to_dict(self) -> dict:
        return {
            "router_name": self.router_name,
            "cause": self.cause.value,
            "confidence": self.confidence,
            "stage": self.stage.value,
            "evidence": self.evidence,
            "recommendation": self.recommendation,
            "anomaly_score": self.anomaly_score,
        }


# ── Playbooks déterministes (une action par cause, auditables) ─────────────
PLAYBOOKS: dict[RootCause, str] = {
    RootCause.EXCEPTED: (
        "Aucune action polling. Vérifier que le device est bien exclu du "
        "dénominateur du KPI et que la catégorie d'exception est documentée."
    ),
    RootCause.NOT_MONITORED: (
        "Créer l'entrée dans GINI/outil de monitoring : nom device + admin IP "
        "depuis la commande technique. Ouvrir un ticket provisioning si le "
        "process d'ajout automatique a échoué."
    ),
    RootCause.WRONG_IP: (
        "Corriger l'Admin/Management IP dans GINI en la réconciliant avec la "
        "source technique (commande / DNAC). Vérifier joignabilité "
        "(ping/telnet) avant re-polling. Cause fréquente : saisie manuelle."
    ),
    RootCause.STATUS_DESYNC: (
        "Aligner le statut commercial et l'état terrain : si cessation client "
        "confirmée → passer le device en 'ceased' dans CIS/GINI et le sortir "
        "du périmètre ; sinon rétablir le service et re-poller."
    ),
    RootCause.SNMP_MISCONFIG: (
        "Vérifier/reconfigurer SNMP sur l'équipement (community string, ACL, "
        "version) et côté orchestrateur. Tester avec snmpwalk depuis la sonde."
    ),
    RootCause.MULTI_SYSTEM_DESALIGNMENT: (
        "Ouvrir une réconciliation multi-systèmes : identifier la source de "
        "vérité (commande technique la plus récente) et propager le statut "
        "vers CIS, Marine, SNOW, ORA. Escalader au Data Owner."
    ),
    RootCause.INSUFFICIENT_DATA: (
        "Corriger ou compléter les données source avant toute action réseau. "
        "Le diagnostic est suspendu afin de ne pas transformer une absence de "
        "données en cause racine."
    ),
    RootCause.UNKNOWN: (
        "Cas non couvert par les règles : transmis à l'investigation "
        "(scoring statistique + agent). Revue humaine requise avant action."
    ),
    RootCause.COMPLIANT: "Aucune action.",
}

_IP_RE = re.compile(
    r"^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
    r"(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$"
)


def is_valid_ip(value) -> bool:
    if value is None:
        return False
    s = str(value).strip()
    if not s or s.lower() in {"nan", "none", "n/a", "na", "-", "0.0.0.0"}:
        return False
    return bool(_IP_RE.match(s))


def norm(value) -> str:
    """Normalise une valeur de cellule pour comparaison robuste."""
    if value is None:
        return ""
    s = str(value).strip().upper()
    return "" if s in {"NAN", "NONE", "N/A", "NA", "-"} else s
