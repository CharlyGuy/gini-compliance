"""
Étage 2 — Isolation Forest sur le RÉSIDU uniquement.
Rôle : détecter des patterns émergents dans les cas UNKNOWN afin de
prioriser l'investigation (étage 3) et suggérer de NOUVELLES règles.
Leçon du projet : les scores IF ne corrèlent pas avec les labels de
compliance → l'IF n'est jamais utilisé comme moteur de décision.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import OrdinalEncoder

FEATURES_NUM = [
    "cis_global_score", "marine_global_score", "snow_global_score",
    "ora_global_score", "fedinv_global_score", "n_systems_disagree",
]
FEATURES_CAT = ["country", "st_type", "router_status", "gini_polling_status"]


class ResidualScorer:
    def __init__(self, contamination: float = 0.15, random_state: int = 42):
        self.model = IsolationForest(
            n_estimators=200, contamination=contamination,
            random_state=random_state,
        )
        self.encoder = OrdinalEncoder(
            handle_unknown="use_encoded_value", unknown_value=-1
        )

    def _matrix(self, df: pd.DataFrame, fit: bool) -> np.ndarray:
        num = df[FEATURES_NUM].fillna(0.0).to_numpy(dtype=float)
        cat_raw = df[FEATURES_CAT].astype(str).fillna("NA")
        cat = (self.encoder.fit_transform(cat_raw) if fit
               else self.encoder.transform(cat_raw))
        return np.hstack([num, cat])

    def fit_score(self, df_residual: pd.DataFrame) -> pd.Series:
        """Score d'anomalie ∈ [0,1] (1 = très atypique) sur le résidu."""
        if len(df_residual) < 10:
            return pd.Series(0.5, index=df_residual.index)
        X = self._matrix(df_residual, fit=True)
        self.model.fit(X)
        raw = -self.model.score_samples(X)          # plus haut = plus anormal
        lo, hi = raw.min(), raw.max()
        scaled = (raw - lo) / (hi - lo) if hi > lo else np.full_like(raw, 0.5)
        return pd.Series(scaled, index=df_residual.index, name="anomaly_score")
