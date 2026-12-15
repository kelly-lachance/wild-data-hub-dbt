# Vigie Hiver

Outil d'anticipation de la tension des lits de médecine pendant les épidémies hivernales d'infections respiratoires aiguës (IRA), en France métropolitaine, à la maille départementale.

## Besoin

Aider le pilotage national (DGOS) à repérer chaque semaine les départements où les lits de médecine risquent de saturer, afin de prioriser les actions. Les passages aux urgences pour IRA servent de signal avancé ; la tension est mesurée sur les lits de médecine (adultes et pédiatrie).

## Sources de données

| Source | Contenu | Maille | Collecte |
|---|---|---|---|
| Odissé (Santé publique France), jeu `ma-region-epidemies-hivernales-ira` | Passages aux urgences, hospitalisations après passage, actes SOS Médecins pour IRA, par classe d'âge | Département × semaine | API Opendatasoft, incrémentale |
| SAE (DREES), années 2022 à 2025 | Lits et journées de médecine (dont pédiatrie), passages aux urgences | Établissement × année | Fichiers CSV/Parquet compilés |

## Architecture

```
API Odissé ──► api_odisse.py ──┐
                               ├──► BigQuery (vigie-hiver.raw_odisse) ──► dbt (staging ► intermediate ► marts)
Fichiers SAE ─► compilation_sae.py ─► charger_sae.py ──┘
```

- **Raw (BigQuery)** : données complètes, en ajout seul, avec `inserted_at` (date de chargement), `row_hash_cle` (identité de la ligne) et `row_hash_contenu` (détection des révisions).
- **dbt** : toutes les règles métier (filtres, typage, dédoublonnage, agrégations, indicateurs).

## Structure du dépôt

```
├── src/
│   ├── api_odisse.py        # collecte IRA (incrémentale, 4 semaines glissantes) + chargement BigQuery
│   ├── compilation_sae.py   # assemblage des tables SAE (ID, MCO, MCOPED, URGENCES2) sur 4 années
│   └── charger_sae.py       # chargement de la SAE compilée dans BigQuery
├── wild_data_hub/           # projet dbt
├── data/                    # données locales (non versionnées)
├── logs/                    # journaux d'exécution (non versionnés)
├── pyproject.toml / uv.lock
└── .env                     # variables locales (non versionné)
```

## Installation

Prérequis : Python, [uv](https://docs.astral.sh/uv/), un projet Google Cloud avec BigQuery et une clé de compte de service.

```bash
uv sync
```

Créer un fichier `.env` à la racine (jamais versionné) :

```
GOOGLE_APPLICATION_CREDENTIALS=chemin/vers/cle_bigquery.json
URL_IRA=https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/ma-region-epidemies-hivernales-ira/exports/json
```

## Utilisation

```bash
# 1. Collecte et chargement IRA
uv run python src/api_odisse.py

# 2. Compilation puis chargement SAE
uv run python src/compilation_sae.py
uv run python src/charger_sae.py

# 3. Transformations dbt
cd wild_data_hub
dbt run
dbt test
```

Relancer un script de chargement n'insère aucun doublon : seules les lignes dont le `row_hash_contenu` est nouveau sont ajoutées.

## Principales règles de gestion

- Périmètre : France métropolitaine. Exclusion des DOM (971 à 976 côté Odissé, 9A à 9F côté SAE) et du code 999 (agrégats régionaux et national).
- Clé unique IRA : `dep` + `date_lib` + `categorie` + `indicateur`. Clé unique SAE : `FI` + `annee`.
- Révisions : en cas de valeur révisée par Santé publique France, la ligne la plus récente (`inserted_at`) est retenue dans dbt.
- Pédiatrie = IRA 00-14 ans ; adultes = 15-64 ans + 65 ans ou plus.
- Lits adultes = `LIT_MED` − `LIT_MED_PED` (les lits pédiatriques sont inclus dans les lits de médecine).

## Stack

Python (requests, pandas, google-cloud-bigquery), Google BigQuery, dbt, Notion (gestion de projet).
