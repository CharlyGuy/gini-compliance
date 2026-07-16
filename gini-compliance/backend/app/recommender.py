"""
Étage 3 — Agent LLM (Claude Fable 5) : investigation du résidu + rédaction.
Rôle strictement borné :
  1. INVESTIGUER les devices UNKNOWN (hypothèses à partir du contexte 7 systèmes)
  2. RÉDIGER des plans d'action lisibles pour les CSM à partir des verdicts
L'agent n'a AUCUN pouvoir de décision sur les causes déterministes.
Activation : GINI_ENABLE_AGENT=1 + ANTHROPIC_API_KEY dans l'environnement.
Sans clé, un fallback déterministe est utilisé (le pipeline reste fonctionnel).
"""
from __future__ import annotations
import json
import os
import pandas as pd
from .domain import PLAYBOOKS, RootCause, Stage, Verdict

MODEL = os.getenv("CLAUDE_MODEL")

INVESTIGATION_PROMPT = """Tu es un ingénieur réseau senior chez Orange Business.
Un équipement est non-compliant au polling GINI et AUCUNE règle déterministe
ne l'explique. Contexte multi-systèmes (CIS, Marine, GINI, FEDINV, SNOW, ORA) :

{context}

Score d'atypicité statistique (0-1) : {score}

Formule au plus 2 hypothèses de cause racine, chacune avec :
- l'hypothèse (une phrase)
- la vérification à faire (une action concrète)
Réponds UNIQUEMENT en JSON: {{"hypotheses":[{{"hypothese":"...","verification":"..."}}]}}"""


def _client():
    try:
        from anthropic import Anthropic
        return Anthropic(timeout=15.0, max_retries=2)
    except Exception:
        return None


def agent_enabled() -> bool:
    return (
        os.getenv("GINI_ENABLE_AGENT", "0") == "1"
        and bool(os.getenv("ANTHROPIC_API_KEY"))
        and bool(MODEL)
    )


def investigate_unknown(row: pd.Series, verdict: Verdict) -> Verdict:
    """Enrichit un verdict UNKNOWN avec des hypothèses d'investigation."""
    if not agent_enabled():
        verdict.recommendation = (
            PLAYBOOKS[RootCause.UNKNOWN]
            + " (Agent désactivé : positionner GINI_ENABLE_AGENT=1 et "
              "ANTHROPIC_API_KEY et CLAUDE_MODEL pour l'investigation automatique.)"
        )
        return verdict

    client = _client()
    if client is None:
        return verdict

    # Only normalized technical signals are sent externally. Customer names,
    # router identifiers and raw IP addresses stay inside the application.
    context = {
        k: str(row.get(k)) for k in (
            "country", "st_type", "router_status", "ip_valid",
            "gini_existence", "gini_polling_status",
            "cis_service_status", "marine_status", "snow_status",
            "n_systems_disagree",
        )
    }
    try:
        msg = client.messages.create(
            model=MODEL, max_tokens=600,
            messages=[{"role": "user", "content": INVESTIGATION_PROMPT.format(
                context=json.dumps(context, ensure_ascii=False, indent=2),
                score=f"{verdict.anomaly_score:.2f}" if verdict.anomaly_score is not None else "n/a",
            )}],
        )
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        data = json.loads(text.strip().removeprefix("```json").removesuffix("```").strip())
        raw_hypotheses = data.get("hypotheses", [])
        hyps = [
            h for h in raw_hypotheses[:2]
            if isinstance(h, dict)
            and isinstance(h.get("hypothese"), str)
            and isinstance(h.get("verification"), str)
        ]
        verdict.stage = Stage.AGENT
        verdict.evidence += [f"Hypothèse agent : {h['hypothese']}" for h in hyps]
        verdict.recommendation = " | ".join(
            f"Vérifier : {h['verification']}" for h in hyps
        ) or verdict.recommendation
    except Exception as exc:  # l'agent ne doit jamais casser le pipeline
        verdict.evidence.append(f"Agent indisponible ({type(exc).__name__})")
    return verdict
