import pandas as pd
import numpy as np
import pytest

from app.residual_ml import SCORE_COLS, ResidualScorer


def test_empty_residual_returns_empty_series():
    frame = pd.DataFrame()
    scores = ResidualScorer().fit_score(frame)
    assert len(scores) == 0


def test_homogeneous_data_has_low_anomaly_score():
    """Tous les systèmes d'accord (score 1.0) → pas d'anomalie."""
    rows = []
    for i in range(10):
        row = {
            "cis_global_score": 1.0,
            "marine_global_score": 1.0,
            "snow_global_score": 1.0,
            "ora_global_score": 1.0,
            "fedinv_global_score": 1.0,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        rows.append(row)
    frame = pd.DataFrame(rows)
    scores = ResidualScorer().fit_score(frame)
    # Variance = 0, data complète, pas de désaccord → score proche de 0
    assert all(s < 0.2 for s in scores), f"Expected low scores, got {scores.tolist()}"


def test_high_variance_scores_elevated_anomaly():
    """Systèmes très désaccordés → score élevé (incertitude)."""
    rows = []
    for i in range(10):
        row = {
            "cis_global_score": 0.1,       # Problème détecté CIS
            "marine_global_score": 0.9,    # Pas de problème Marine
            "snow_global_score": 0.2,      # Problème SNOW
            "ora_global_score": 0.8,       # Pas de problème ORA
            "fedinv_global_score": 0.5,    # Incertain FEDINV
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        rows.append(row)
    frame = pd.DataFrame(rows)
    scores = ResidualScorer().fit_score(frame)
    # Variance élevée + désaccord multi-systèmes → score > 0.5
    assert all(s > 0.4 for s in scores), f"Expected high scores, got {scores.tolist()}"


def test_missing_data_increases_score():
    """Données manquantes → incertitude augmente."""
    rows = [
        {
            "cis_global_score": 0.5,
            "marine_global_score": np.nan,  # Manquant
            "snow_global_score": np.nan,    # Manquant
            "ora_global_score": 0.5,
            "fedinv_global_score": np.nan,  # Manquant
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
    ]
    frame = pd.DataFrame(rows)
    scores = ResidualScorer().fit_score(frame)
    # 3/5 systèmes manquants → 60% missing * 0.30 poids = 0.18
    # Variance + désaccord aussi contribuent un peu
    assert scores.iloc[0] > 0.15, f"Expected score > 0.15 for missing data, got {scores.iloc[0]}"


def test_atypical_pattern_polling_failed_but_ip_valid():
    """Pattern atypique: IP valide mais polling échoue."""
    rows = [
        {
            "cis_global_score": 1.0,
            "marine_global_score": 1.0,
            "snow_global_score": 1.0,
            "ora_global_score": 1.0,
            "fedinv_global_score": 1.0,
            "ip_valid": True,         # IP OK
            "polling_ok": False,      # Mais polling échoue (atypique)
            "router_active": True,
        }
    ]
    frame = pd.DataFrame(rows)
    scores = ResidualScorer().fit_score(frame)
    # Pattern "odd_polling" +0.3 * 0.10 poids = +0.03
    # Variance = 0, pas d'autres signaux
    assert scores.iloc[0] > 0.02, f"Expected score > 0.02 for atypical pattern, got {scores.iloc[0]}"


def test_scores_are_normalized_0_1():
    """Tous les scores doivent être dans [0, 1]."""
    rows = []
    for i in range(20):
        row = {
            "cis_global_score": np.random.uniform(0, 1),
            "marine_global_score": np.random.uniform(0, 1),
            "snow_global_score": np.random.uniform(0, 1),
            "ora_global_score": np.random.uniform(0, 1),
            "fedinv_global_score": np.random.uniform(0, 1),
            "ip_valid": np.random.choice([True, False]),
            "polling_ok": np.random.choice([True, False]),
            "router_active": np.random.choice([True, False]),
        }
        rows.append(row)
    frame = pd.DataFrame(rows)
    scores = ResidualScorer().fit_score(frame)
    assert scores.between(0.0, 1.0).all(), "All scores must be in [0, 1]"


def test_score_deterministic_with_same_data():
    """Scores déterministes (pas de randomness ML)."""
    rows = [
        {
            "cis_global_score": 0.5,
            "marine_global_score": 0.5,
            "snow_global_score": 0.5,
            "ora_global_score": 0.5,
            "fedinv_global_score": 0.5,
        }
    ]
    frame = pd.DataFrame(rows)
    scores1 = ResidualScorer().fit_score(frame)
    scores2 = ResidualScorer().fit_score(frame)
    # Même données → même score (déterministe)
    assert scores1.iloc[0] == scores2.iloc[0], "Scoring must be deterministic"
