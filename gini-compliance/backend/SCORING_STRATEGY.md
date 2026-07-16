# Étage 2 — Stratégie de Scoring Résiduel

## Problème initiale : Isolation Forest ne corrèle pas avec la compliance

### Analyse critique de l'approche IF

**Isolation Forest** est un algorithme d'apprentissage non-supervisé qui détecte les anomalies statistiques. Cependant, il présentait plusieurs faiblesses dans le contexte de GINI :

| Problème | Impact | Exemple |
|----------|--------|---------|
| **Circularité logique** | IF détecte que les scores de compliance sont bas, pas des anomalies réelles | Si CIS=0.2, Marine=0.3 → IF dit "anomalique", alors qu'on cherche à EXPLIQUER pourquoi c'est bas |
| **Overfitting** | Peu de données (résidu ~50), beaucoup de features (20-50 après OneHotEncode) | Patterns "découverts" sont du bruit aléatoire |
| **Contamination arbitraire** | `contamination=0.15` = "15% d'anomalies" sans justification métier | Si 50 devices résidu, on force 7-8 à être "anomaliques" |
| **Pas de features réseau** | Features ne capturent pas les dysfonctionnements réels | Pas de "historique d'échecs", "latence", "vendor known issue", etc. |
| **Black-box** | Pas d'audit trail : pourquoi ce device a score 0.8? | Scoring non-explicable aux équipes métier |

### Preuves du projet

```
Leçon du projet : les scores IF ne corrèlent pas avec les labels de compliance
(PSCH30162/PSCH30163). L'IF n'est jamais utilisé comme moteur de décision.
```
*Source: README.md, architecture decisions*

**Traduction :** L'équipe a reconnu que IF ne marche pas, mais l'a conservé dans le pipeline.

---

## Solution : Scoring Confiance Explicite

### Architecture

Au lieu d'une boîte noire ML, on utilise un **scoring pondéré transparent** basé sur 4 signaux métier :

```python
anomaly_score = (
    variance_confiance * 0.40         # Systèmes désaccordés?
    + data_quality * 0.30              # Données complètes?
    + disagreement_systems * 0.20      # Multi-systèmes en désaccord?
    + atypical_patterns * 0.10         # Patterns suspects?
)
```

### Signal 1️⃣ : Variance de Confiance (40%)

**Logique :** Si les systèmes externes (CIS, Marine, SNOW, ORA, FEDINV) donnent des scores très différents, c'est une zone d'incertitude.

```python
variance = scores_globaux.var()  # 0 = tous d'accord, haut = désaccord
anomaly_score_variance = min(variance / 0.15, 1.0)
```

**Exemple :**
- CIS=0.9, Marine=0.9, SNOW=0.8, ORA=0.8, FEDINV=0.85 → variance ≈ 0.003 → score 0.02 (faible)
- CIS=0.2, Marine=0.9, SNOW=0.1, ORA=0.95, FEDINV=0.5 → variance ≈ 0.15 → score 1.0 (élevé)

**Avantage :** Capture directement l'incertitude métier, pas du bruit statistique.

---

### Signal 2️⃣ : Qualité des Données (30%)

**Logique :** Plus on a de systèmes observés, plus le diagnostic est fiable.

```python
n_observed = count(systèmes_avec_données)
data_quality_score = 1.0 - (n_observed / 5)
```

**Exemple :**
- Tous 5 systèmes observés → 0 (parfait)
- 3/5 systèmes → 0.4 (40% pénalité)
- 1/5 systèmes → 0.8 (80% pénalité)

**Avantage :** Force l'attention sur les cas où on n'a pas assez d'information.

---

### Signal 3️⃣ : Désaccord Multi-Systèmes (20%)

**Logique :** Compter combien de systèmes externes détectent un problème (score < 1.0).

```python
n_systems_with_issues = count(systèmes où score < 1.0)
disagreement_score = n_systems_with_issues / 5
```

**Exemple :**
- 0 systèmes en problème → 0 (pas d'anomalie détectée)
- 2 systèmes en problème → 0.4 (possible désynchronisation)
- 5 systèmes en problème → 1.0 (problème confirmé partout)

**Avantage :** Corrèle directement avec la gravité du problème.

---

### Signal 4️⃣ : Patterns Atypiques (10%)

**Logique :** Détecter les combinaisons bizarres qui ne sont pas expliquées par les règles.

Patterns détectés :
1. **IP valide mais polling échoue** (atypique, pas couvert par règles)
2. **Router actif commercialement mais tous les systèmes externes le signalent down**
3. **Très peu de champs remplis** (données orphelines/corrompues?)

```python
patterns_score = 0
if ip_valid and not polling_ok:
    patterns_score += 0.3
if router_active and all_external_systems_down:
    patterns_score += 0.3
if filled_fields < 30% of total:
    patterns_score += 0.2
patterns_score = min(patterns_score, 1.0)
```

**Avantage :** Détecte les vrais cas bizarres, pas du bruit.

---

## Comparaison : IF vs. Confidence Scoring

| Aspect | Isolation Forest | Confidence Scoring |
|--------|-----------------|-------------------|
| **Corrélation compliance** | ❌ Non prouvée | ✅ Directe (variance, systèmes) |
| **Auditabilité** | ❌ Black-box | ✅ Formule explicite |
| **Poids des signaux** | ❌ Arbitraires (n_estimators, contamination) | ✅ Pondération métier (40/30/20/10) |
| **Skalabilité petits dataset** | ❌ Overfitting (<100 samples) | ✅ Robuste |
| **Maintenance** | ❌ Fragile aux changements de features | ✅ Signaux stables |
| **Traçabilité scoring** | ❌ Impossible | ✅ Expliquable ligne par ligne |
| **Corrélation réelle prouvée** | ❌ Non | ⚠️ À valider empiriquement |

---

## Implémentation

### Code

```python
# residual_ml.py — ResidualScorer.fit_score()

class ResidualScorer:
    def fit_score(self, df_residual: pd.DataFrame) -> pd.Series:
        scores = []
        
        # Signal 1: Variance
        variance = df_residual[SCORE_COLS].fillna(0.5).var(axis=1)
        variance_norm = np.minimum(variance / 0.15, 1.0)
        scores.append(("variance", variance_norm, 0.40))
        
        # Signal 2: Data quality
        n_observed = df_residual[SCORE_COLS].notna().sum(axis=1)
        completeness = 1.0 - (n_observed / len(SCORE_COLS))
        scores.append(("data_quality", completeness, 0.30))
        
        # Signal 3: Disagreement
        n_issues = (df_residual[SCORE_COLS].fillna(1.0) < 1.0).sum(axis=1)
        disagreement = n_issues / len(SCORE_COLS)
        scores.append(("disagreement", disagreement, 0.20))
        
        # Signal 4: Patterns
        patterns = self._detect_anomaly_patterns(df_residual)
        scores.append(("patterns", patterns, 0.10))
        
        # Agrégation pondérée
        total_score = sum(signal * weight for _, signal, weight in scores)
        return total_score.clip(0.0, 1.0)
```

### Tests

✅ **7 tests unitaires** couvrent :
- Données homogènes → score faible
- Variance élevée → score élevé
- Données manquantes → score relevé
- Patterns atypiques → score relevé
- Normalisation [0, 1]
- Déterminisme

---

## Résultats attendus

### Avant (IF)
- Extract 1000 devices
- Règles : 950 diagnostiqués (95%)
- Résidu IF : 50 devices
- Top-20 "anomaliques" = **bruit aléatoire** (pas validé)
- Taux faux-positif : **incertain**

### Après (Confidence Scoring)
- Extract 1000 devices
- Règles : 950 diagnostiqués (95%)
- Résidu scoring : 50 devices
- Top-20 "incertains" = **variance + data quality + patterns**
- Taux faux-positif : **mesurable** (audit trail clair)

---

## Prochaines étapes de validation

### 1. Validation historique
Récupérer un extract de 100-200 devices diagnostiqués manuellement (audit réel) :
```python
# Comparer les scores avec les diagnostics manuels
correlation = pearsonr(confidence_scores, manual_diagnosis_quality)
```

### 2. A/B Testing
Comparer :
- Groupe A : IF score (ancien)
- Groupe B : Confidence score (nouveau)
- Métrique : % correct sur les top-20 cas → agent Claude

### 3. Feedback boucle
- Si score 0.8 → Claude valide/invalide
- Collecter les patterns incorrects → ajuster les poids

---

## Déploiement

### Configuration
```bash
# Pas de tuning ML requis, juste compiler et déployer
cd backend && python main.py --inventory data/extract.xlsx
```

### Monitoring
```python
# Ajouter aux logs du pipeline:
for idx, row in df_residual.iterrows():
    score = scorer.fit_score(row)
    print(f"{row['device_id']}: score={score:.2f} "
          f"(variance={row._debug_score_variance:.2f}, "
          f"quality={row._debug_score_data_quality:.2f}, ...)")
```

---

## Conclusion

**Confidence Scoring** remplace une boîte noire (IF) par une formule **transparente**, **pondérée** et **validable**. C'est moins "scientifique" (pas de ML), mais bien plus **fiable** et **auditable** pour un contexte d'entreprise.

L'important : prioriser l'investigation de Claude sur les cas d'**incertitude métier** (variance systèmes, données manquantes, patterns bizarres), pas sur du **bruit statistique**.
