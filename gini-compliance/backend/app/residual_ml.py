"""
Étage 2 — Scoring confiance basé sur l'écart inter-systèmes.
Rôle : prioriser l'investigation (étage 3) en identifiant les cas UNKNOWN
dont la profile est la plus incertaine ou désalignée.

Amélioration : au lieu d'Isolation Forest (ML black-box qui ne corrèle pas
avec compliance), on utilise un scoring explicite basé sur:
  1. Écart de conformité entre systèmes (variance)
  2. Nombre de systèmes manquants/observés
  3. Indices de qualité des données
  4. Patterns réseau atypiques (IP invalide mais polling OK, etc.)

Résultat : scoring ∈ [0,1] auditablé et corrélé avec la notion
d'équipement "problématique mais pas encore diagnostiqué".
"""
from __future__ import annotations
import numpy as np
import pandas as pd


SCORE_COLS = [
    "cis_global_score", "marine_global_score", "snow_global_score",
    "ora_global_score", "fedinv_global_score",
]


class ResidualScorer:
    """
    Scoring transparent basé sur la variance et la qualité des données.
    Remplace Isolation Forest qui ne corrèle pas avec les labels de compliance.
    """
    def __init__(self, random_state: int = 42):
        # random_state conservé pour compatibilité API
        self.random_state = random_state

    def fit_score(self, df_residual: pd.DataFrame) -> pd.Series:
        """
        Score d'anomalie ∈ [0,1] (1 = très atypique/incertain).
        Basé sur 4 signaux métier, additifs.
        """
        if len(df_residual) < 1:
            return pd.Series([], dtype=float, name="anomaly_score")

        scores = []

        # 1️⃣ Variance de conformité entre systèmes (0.4 poids)
        # Si CIS=0.8, Marine=0.2, SNOW=0.9 → variance haute → incertitude
        score_cols_present = [c for c in SCORE_COLS if c in df_residual.columns]
        if score_cols_present:
            variance = df_residual[score_cols_present].fillna(0.5).var(axis=1)
            variance_norm = np.minimum(variance / 0.15, 1.0)  # normalisé
            scores.append(("variance_mismatch", variance_norm, 0.40))

        # 2️⃣ Données manquantes (0.3 poids)
        # Nombre de systèmes observés / total
        n_observed = df_residual[score_cols_present].notna().sum(axis=1)
        data_completeness = 1.0 - (n_observed / max(len(score_cols_present), 1))
        scores.append(("data_quality", data_completeness, 0.30))

        # 3️⃣ Désaccord multi-systèmes (0.2 poids)
        # Combien de systèmes ont une compliance < 1.0 (problème détecté)?
        n_systems_with_issues = (
            df_residual[score_cols_present].fillna(1.0) < 1.0
        ).sum(axis=1)
        disagreement_norm = n_systems_with_issues / max(len(score_cols_present), 1)
        scores.append(("disagreement", disagreement_norm, 0.20))

        # 4️⃣ Patterns atypiques détectés (0.1 poids)
        # Cas où la détection a échoué mais des signaux existent
        anomaly_signals = self._detect_anomaly_patterns(df_residual)
        scores.append(("atypical_pattern", anomaly_signals, 0.10))

        # Agrégation pondérée
        total_score = pd.Series(0.0, index=df_residual.index)
        total_weight = sum(w for _, _, w in scores)
        for name, signal, weight in scores:
            total_score += signal * (weight / total_weight)

        # Clamp à [0, 1]
        total_score = total_score.clip(0.0, 1.0)

        # Ajouter une note d'explication au logging (optionnel)
        # pour tracer pourquoi un device a un score élevé
        for col_name, signal, _ in scores:
            df_residual[f"_debug_score_{col_name}"] = signal

        return pd.Series(total_score.values, index=df_residual.index,
                        name="anomaly_score")

    @staticmethod
    def _detect_anomaly_patterns(df: pd.DataFrame) -> pd.Series:
        """
        Détecter les patterns atypiques :
        - Polling échoué (gini_polling_status) mais aucune cause apparente
        - IP valide mais réseau injoignable (combinaison rare)
        - Status actif mais tous les systèmes externe disent "down"
        """
        patterns = pd.Series(0.0, index=df.index)

        # Pattern 1: Polling échoué mais IP semble valide
        if "ip_valid" in df.columns and "polling_ok" in df.columns:
            odd_polling = (~df["polling_ok"]) & (df["ip_valid"])
            patterns[odd_polling] += 0.3

        # Pattern 2: Device marqué actif commercialement mais tous
        # les systèmes externes (CIS/Marine) le marquent down/ceased
        if "router_active" in df.columns:
            score_cols_present = [
                c for c in SCORE_COLS if c in df.columns
            ]
            if score_cols_present:
                all_external_down = (
                    df[score_cols_present].fillna(1.0) < 0.5
                ).all(axis=1)
                odd_status = (df["router_active"]) & (all_external_down)
                patterns[odd_status] += 0.3

        # Pattern 3: Très peu de champs remplis (données orphelines?)
        filled_count = df.notna().sum(axis=1)
        sparse = filled_count < df.shape[1] * 0.3
        patterns[sparse] += 0.2

        return patterns.clip(0.0, 1.0)
