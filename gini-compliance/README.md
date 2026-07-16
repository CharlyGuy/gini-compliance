# GINI Compliance Engine — Architecture hybride 3 étages

Résolution de la non-compliance GINI (KPI < 95%) chez Orange Business.
**Principe directeur : la non-compliance est un fait vérifiable, pas une
prédiction.** Les règles décident, le ML priorise le résidu, l'agent
investigue et rédige — jamais l'inverse.

## Architecture

```
Extracts 7 systèmes (CIS, Marine, GINI, FEDINV, SNOW, ORA, DNAC)
        │
        ▼
[Backend Python / FastAPI]
  1. reconciliation.py  — normalisation + signaux d'accord inter-systèmes
  2. rules_engine.py    — arbre déterministe : EXCEPTED, NOT_MONITORED,
                          WRONG_IP, STATUS_DESYNC, SNMP_MISCONFIG,
                          MULTI_DESALIGN  (auditables, testés)
  3. residual_ml.py     — Isolation Forest SUR LE RÉSIDU UNKNOWN uniquement
  4. recommender.py     — agent Claude (Fable 5) : investigation du résidu
                          + hypothèses (optionnel, GINI_ENABLE_AGENT=1)
        │  API REST /api/summary /api/devices /api/devices/{id}
        ▼
[Front-end F# + Fable + Elmish]  — console CSM
  Domain.fs : RootCause = Discriminated Union → matching exhaustif compilé
```

## Lancer le backend (2 minutes)

```bash
cd backend
pip install -r requirements.txt
# Placer l'extract consolidé dans data/ (ex: final_match_1000.xlsx)
python main.py --inventory data/final_match_1000.xlsx   # exécution CLI
uvicorn app.api:app --reload --port 8000                # ou mode API
```

Résultat validé sur l'extract réel de 1000 devices non-compliant :
513 exceptions (hors KPI), 233 WRONG_IP, 195 SNMP_MISCONFIG,
47 NOT_MONITORED, 12 MULTI_DESALIGN — **couverture règles : 100%,
< 1 seconde, 0 appel LLM.**

Exports Power BI : `outputs/diagnostics.csv`, `outputs/action_plan.csv`.

## Activer l'agent (étage 3, optionnel)

```bash
export ANTHROPIC_API_KEY=sk-ant-...
export GINI_ENABLE_AGENT=1
export CLAUDE_MODEL=claude-fable-5   # ou claude-haiku-4-5 pour le coût
```
L'agent n'est appelé QUE sur les K cas UNKNOWN les plus atypiques
(K=20 par défaut). Sans clé, le pipeline reste 100% fonctionnel.

## Lancer le front F#/Fable

Prérequis : .NET SDK 8 + Node 18+.
```bash
cd frontend
dotnet tool install -g fable        # une fois
npm install
npm start                            # Fable watch + Vite (port 5173, proxy → 8000)
```

## Tests

```bash
cd backend && python -m pytest tests/ -v   # 11 tests, 1 par cause racine + priorités
```

## Décisions d'architecture (à défendre en soutenance)

1. **Règles avant ML** : les 5 causes racines sont des faits déterministes
   (jointures, comparaisons). Un LLM à 30s/device pour vérifier une égalité
   de champs = coût, latence et non-déterminisme sans gain.
2. **IF confiné au résidu** : le projet a démontré empiriquement que les
   scores IF ne corrèlent pas avec les labels de compliance
   (PSCH30162/PSCH30163). L'IF sert à PRIORISER l'investigation, pas à décider.
3. **Agent = employé junior supervisé** : hypothèses + rédaction, jamais
   d'action autonome sur la production. Auditabilité "Orange Restricted".
4. **F#/Fable côté front uniquement** : DUs + matching exhaustif = une cause
   racine ajoutée sans écran mis à jour = erreur de COMPILATION.
   Le cœur data reste en Python (écosystème, maintenabilité chez OB).
5. **KPI en deux lectures** : brut vs scope (exceptions sorties du
   dénominateur) — sur l'extract réel, 51% des "non-compliant" sont des
   exceptions légitimes : le KPI réel est mécaniquement sous-évalué.
