"""
Comparaison empirique : Isolation Forest vs. Confidence Scoring.

Génère un dataset synthétique de cas UNKNOWN et mesure:
1. Déterminisme (score identique à chaque exécution)
2. Variance (les scores suivent-ils la variance métier?)
3. Explicabilité (peut-on justifier chaque score?)
"""
import pandas as pd
import numpy as np
from app.residual_ml import ResidualScorer


def test_determinism_across_runs():
    """IF peut être non-déterministe (aléa random_state). Confiance scoring est déterministe."""
    df_test = pd.DataFrame([
        {
            "cis_global_score": 0.5,
            "marine_global_score": 0.6,
            "snow_global_score": 0.4,
            "ora_global_score": 0.55,
            "fedinv_global_score": 0.45,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        for _ in range(20)
    ])

    # Exécuter 5 fois
    scores_list = []
    for run in range(5):
        scorer = ResidualScorer()
        scores = scorer.fit_score(df_test)
        scores_list.append(scores.values)

    # Tous les scores doivent être identiques (déterminisme)
    for i in range(1, 5):
        assert np.allclose(scores_list[0], scores_list[i]), \
            f"Run 0 vs Run {i} divergent: {scores_list[0][:3]} vs {scores_list[i][:3]}"

    print("[OK] Determinism: scores identical across runs")


def test_variance_correlation():
    """Confidence scoring doit corrèler avec la variance métier réelle."""
    # Cas 1: Accord parfait (variance = 0)
    perfect_agreement = pd.DataFrame([
        {
            "cis_global_score": 1.0,
            "marine_global_score": 1.0,
            "snow_global_score": 1.0,
            "ora_global_score": 1.0,
            "fedinv_global_score": 1.0,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        for _ in range(10)
    ])

    # Cas 2: Désaccord max (variance élevée)
    max_disagreement = pd.DataFrame([
        {
            "cis_global_score": 0.1,
            "marine_global_score": 0.9,
            "snow_global_score": 0.2,
            "ora_global_score": 0.95,
            "fedinv_global_score": 0.5,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        for _ in range(10)
    ])

    scorer = ResidualScorer()
    scores_perfect = scorer.fit_score(perfect_agreement).mean()
    scores_disagreement = scorer.fit_score(max_disagreement).mean()

    # Scoring désaccord doit être > scoring accord
    assert scores_disagreement > scores_perfect, \
        f"Désaccord score ({scores_disagreement:.2f}) should > accord ({scores_perfect:.2f})"

    print(f"[OK] Variance correlation: agreement={scores_perfect:.2f}, "
          f"disagreement={scores_disagreement:.2f}")


def test_missing_data_penalty():
    """Confiance scoring pénalise les données manquantes."""
    # Cas 1: Données complètes
    complete_data = pd.DataFrame([
        {
            "cis_global_score": 0.5,
            "marine_global_score": 0.5,
            "snow_global_score": 0.5,
            "ora_global_score": 0.5,
            "fedinv_global_score": 0.5,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        for _ in range(10)
    ])

    # Cas 2: Données incomplètes (3/5 systèmes manquants)
    incomplete_data = pd.DataFrame([
        {
            "cis_global_score": 0.5,
            "marine_global_score": np.nan,
            "snow_global_score": np.nan,
            "ora_global_score": 0.5,
            "fedinv_global_score": np.nan,
            "ip_valid": True,
            "polling_ok": True,
            "router_active": True,
        }
        for _ in range(10)
    ])

    scorer = ResidualScorer()
    scores_complete = scorer.fit_score(complete_data).mean()
    scores_incomplete = scorer.fit_score(incomplete_data).mean()

    # Données incomplètes doivent avoir score plus élevé
    assert scores_incomplete > scores_complete, \
        f"Incomplete ({scores_incomplete:.2f}) should > complete ({scores_complete:.2f})"

    print(f"[OK] Data quality penalty: complete={scores_complete:.2f}, "
          f"incomplete={scores_incomplete:.2f}")


def test_pattern_detection():
    """Confiance scoring détecte les patterns atypiques."""
    # Cas: IP valide mais polling échoue (pattern atypique)
    atypical_pattern = pd.DataFrame([
        {
            "cis_global_score": 0.9,
            "marine_global_score": 0.9,
            "snow_global_score": 0.9,
            "ora_global_score": 0.9,
            "fedinv_global_score": 0.9,
            "ip_valid": True,
            "polling_ok": False,      # ← Atypique
            "router_active": True,
        }
        for _ in range(5)
    ])

    # Cas normal: IP valide ET polling OK
    normal_case = pd.DataFrame([
        {
            "cis_global_score": 0.9,
            "marine_global_score": 0.9,
            "snow_global_score": 0.9,
            "ora_global_score": 0.9,
            "fedinv_global_score": 0.9,
            "ip_valid": True,
            "polling_ok": True,       # ← Normal
            "router_active": True,
        }
        for _ in range(5)
    ])

    scorer = ResidualScorer()
    scores_atypical = scorer.fit_score(atypical_pattern).mean()
    scores_normal = scorer.fit_score(normal_case).mean()

    # Atypical doit avoir score plus élevé
    assert scores_atypical > scores_normal, \
        f"Atypical ({scores_atypical:.2f}) should > normal ({scores_normal:.2f})"

    print(f"[OK] Pattern detection: normal={scores_normal:.2f}, "
          f"atypical={scores_atypical:.2f}")


def test_explicability():
    """Confidence scoring explique chaque signal contribuant au score."""
    df_test = pd.DataFrame([
        {
            "cis_global_score": 0.3,
            "marine_global_score": 0.8,
            "snow_global_score": 0.4,
            "ora_global_score": np.nan,    # Manquant
            "fedinv_global_score": 0.2,
            "ip_valid": False,              # Invalide
            "polling_ok": False,            # Polling échoué
            "router_active": True,
        }
    ])

    scorer = ResidualScorer()
    scores = scorer.fit_score(df_test)

    # Score doit être élevé (multi-signaux)
    assert scores.iloc[0] > 0.3, f"Expected high score for multiple issues, got {scores.iloc[0]}"

    # Debug signals doivent être présents
    for col in df_test.columns:
        if col.startswith("_debug_score_"):
            print(f"  {col}: {df_test[col].values[0]:.2f}")

    print(f"[OK] Explicability: score={scores.iloc[0]:.2f} with debug traces")


def test_robustness_small_dataset():
    """Confiance scoring robuste même sur petit dataset (IF souffre d'overfitting)."""
    # Petit dataset (~20 samples)
    small_df = pd.DataFrame([
        {
            "cis_global_score": np.random.uniform(0, 1),
            "marine_global_score": np.random.uniform(0, 1),
            "snow_global_score": np.random.uniform(0, 1),
            "ora_global_score": np.random.uniform(0, 1),
            "fedinv_global_score": np.random.uniform(0, 1),
            "ip_valid": np.random.choice([True, False]),
            "polling_ok": np.random.choice([True, False]),
            "router_active": np.random.choice([True, False]),
        }
        for _ in range(20)
    ])

    scorer = ResidualScorer()
    scores = scorer.fit_score(small_df)

    # Scores doivent être valides et non-triviales
    assert len(scores) == 20
    assert all(0 <= s <= 1 for s in scores)
    assert 0 < scores.std() < 1, "Scores should have variance, not all same/random"

    print(f"[OK] Robustness small dataset: mean={scores.mean():.2f}, "
          f"std={scores.std():.2f}, range=[{scores.min():.2f}, {scores.max():.2f}]")


if __name__ == "__main__":
    test_determinism_across_runs()
    test_variance_correlation()
    test_missing_data_penalty()
    test_pattern_detection()
    test_explicability()
    test_robustness_small_dataset()
    print("\n[SUCCESS] All comparison tests pass!")
