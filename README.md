# Prix des carburants : où et quand faire le plein au meilleur prix

Projet 1 DIA2 (UE01), HETIC, 2026-2027. Groupe 1.

## Contexte
Le commanditaire est une fédération régionale de transporteurs routiers (fictive), pour qui le carburant est le premier poste de dépense après les salaires.

Question posée : « Nous voulons savoir où et quand faire le plein coûte le moins cher, quel est le surcoût réel des autoroutes et comment les prix ont réagi aux chocs récents. »

Sujet retenu : **n° 10, Prix des carburants** (annexe A du CDC-DIA2-UE01-2026).

## Questions analytiques
Version v1 validée par le commanditaire le 28/10/2026 (détail et colonnes : [`docs/questions.md`](docs/questions.md)).

1. **Où** le gazole est-il le moins cher dans la région ?
2. **À quel moment** le plein coûte-t-il le moins cher ?
3. Quel est le **surcoût réel de l'autoroute** ?
4. **Comment le prix a-t-il évolué** sur la période ?

Toute modification ultérieure des questions est soumise par écrit au commanditaire et tracée ici.

## Données

- **Producteur** : Ministère de l'Économie (ministères économiques et financiers)
- **Licence** : [Licence Ouverte Etalab 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence)
- **Sources** :
  - Historique annuel (XML) : ministère de l'Économie, [rubrique open data](https://www.prix-carburants.gouv.fr/rubrique/opendata/)
  - Flux v2 (CSV) : data.gouv.fr, [page du jeu de données](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) (choix du format : D-10)
- **URL téléchargées par `src/download.py`** :
  - https://donnees.roulez-eco.fr/opendata/annee/2021 (idem 2022, 2023)
  - https://www.data.gouv.fr/api/1/datasets/r/edd67f5b-46d0-4663-9de9-e5db1c880160
- **Date de téléchargement** : 2026-10-28
- **Dernière mise à jour des données (producteur)** : 18/04/2024 (en-tête HTTP des fichiers annuels 2021 à 2023)
- **Périmètre retenu** : Île-de-France, 2021 à 2023, gazole, validé par le commanditaire le 28/10/2026 (D-06, D-07, Q-06)
- **Source supplémentaire (cartes du tableau de bord)** : contours des départements d'Île-de-France, fichier `data/external/departements_idf.geojson` (9 Ko, versionné).
  - **Producteur** : IGN pour les tracés (Admin Express COG, édition 2018) et INSEE pour les noms et codes (millésime 2018), dans une version simplifiée diffusée par le dépôt [`france-geojson`](https://github.com/gregoiredavid/france-geojson) de Grégoire David.
  - **Licence** : Licence Ouverte (données IGN Admin Express). Licence propre du dépôt `france-geojson` à vérifier avant fusion.
  - **Ajouté au dépôt** : 13/12/2026 (commit `22071ed`).
  - **Statut** : demande d'accord au commanditaire à envoyer (Q-07, `docs/questions.md`). La PR #70 n'est pas fusionnée avant sa réponse (CDC §3).

## Installation
Prérequis : Python 3.11 ou plus, Git.

```
git clone https://github.com/NoeChv-n/projet1-groupe1.git
cd projet1-groupe1
python -m venv .venv
```

Activer l'environnement, selon votre terminal :

| Terminal | Commande |
|---|---|
| Invite de commandes Windows (`cmd`) | `.venv\Scripts\activate` |
| PowerShell | `.venv\Scripts\Activate.ps1` |
| Git Bash (Windows) | `source .venv/Scripts/activate` |
| macOS et Linux | `source .venv/bin/activate` |

`(.venv)` apparaît alors au début de la ligne. À refaire à chaque nouveau terminal. Puis :

```
pip install -r requirements.txt
```

Toutes les commandes suivantes se lancent depuis la racine du dépôt, avec le `.venv` activé.
Dans VS Code, choisir le noyau des notebooks : Select Kernel > Python Environments > .venv

## Reproduire l'analyse

Les notebooks `01_*` sont facultatifs. `01_exploration_stations.ipynb` lit le fichier `data/raw/PrixCarburants_annuel_2021.xml`, qui n'est pas produit par `src/download.py` : il faut d'abord décompresser `data/raw/historique_2021.zip` dans `data/raw/`. À corriger : lire le zip directement ou extraire le fichier dans `download.py`.

Depuis la racine du projet, installez les dépendances (`pip install -r requirements.txt`), puis suivez le tableau ci-dessous dans l'ordre, de l'étape 1 à l'étape 6.

Ordre d'exécution (D-12). Chaque notebook : Restart + Run All.

| Étape | Commande / notebook | Fichier produit |
|---|---|---|
| 1 | `python src/download.py` | `data/raw/historique_2021.zip` à `2023.zip`, `data/raw/flux_v2.csv` |
| 2 | `notebooks/02_nettoyage_historique.ipynb` | `data/processed/historique_gazole_idf.parquet` |
| 3 | `notebooks/02_nettoyage_stations.ipynb` | `data/processed/stations_idf.parquet` |
| 4 | `notebooks/02_jointure.ipynb` | `data/processed/historique_joint_idf.parquet` |
| 5 | `notebooks/03_analyse.ipynb` | 4 graphiques dans `figures/` |
| 6 | `streamlit run app/dashboard.py` | tableau de bord dans le navigateur |

Le fichier `data/external/departements_idf.geojson` (contours des cartes de l'étape 6) est versionné : il n'y a aucune étape de téléchargement. S'il manque, le tableau de bord affiche « Cartes indisponibles » à la place des cartes.

### Écarts par rapport à l'annexe B du CDC
- `notebooks/` : plusieurs notebooks au lieu d'un seul `01_exploration.ipynb`, un propriétaire par fichier (D-12).
- `figures/` : graphiques des hypothèses H-1 à H-4, produits par `03_analyse` et versionnés (D-23).
- `data/external/` : contours des départements pour les cartes du tableau de bord (source supplémentaire, Q-07).

## Résultats principaux

Gazole, Île-de-France, 2021-2023. Prix médians par station, écarts en cts/L (1 ct/L = 1 € pour un plein de 100 L).

1. **L'autoroute est plus chère** : +8,8 cts/L en médiane à semaine identique, 153 semaines sur 157 (H-1).
2. **Paris est le département le plus cher chaque année** : la grande couronne coûte 12,6 à 14,9 cts/L de moins en 2021 et en 2023, mais seulement 3,4 à 4,2 cts/L de moins en 2022 (H-2).
3. **Aucun mois ni jour de la semaine n'est régulièrement moins cher** : le lieu du plein compte plus que le moment (H-4 infirmée, QA-2).
4. **2022 concentre les à-coups** : le prix médian culmine à 2,184 €/L fin juin, et 9 des 10 plus fortes variations hebdomadaires ont lieu cette année-là, jusqu'à +24,9 cts/L en une semaine (QA-4).
5. **Les changements de la remise à la pompe coïncident avec des variations de prix de même sens**, d'une ampleur comparable 3 fois sur 4 (H-3, nuancée).

Le détail et les recommandations au commanditaire sont dans la synthèse statistique de `notebooks/03_analyse.ipynb`.

## Limites

- **Coïncidences, pas des causes** : les évolutions du marché ne sont pas contrôlées. Les liens avec la remise ou avec les chocs de 2022 sont des coïncidences de calendrier, pas des effets mesurés.
- **Échelle des prix de 2021** : les prix de 2021 sont publiés en millièmes d'euro et ont été divisés par 1 000. Ce changement d'échelle a été constaté dans les données, mais il n'est pas confirmé par la documentation du producteur (ANO-06).
- **Stations fermées** : 121 stations sur 908 (7,8 % des relevés) n'existent plus dans le flux actuel. Elles sont conservées, mais leur département est déduit du code postal et elles ne peuvent pas être placées sur une carte (ANO-13).
- **Remise à la pompe de 2022** : d'avril à décembre 2022, les prix intègrent une remise de l'État. Une comparaison qui encadre ces dates peut refléter la remise autant que le marché (ANO-08).
- **Petits effectifs** : l'autoroute compte 26 à 39 stations par semaine. Un département n'est commenté que s'il a au moins 5 stations d'autoroute (D-19), ce qui en exclut trois (92, 93, 94). Les classements de communes reposent souvent sur 5 à 7 stations.
- **Grille hebdomadaire** : une semaine à cheval sur deux années est comptée dans l'année de son dimanche (ANO-17).
- **Traçabilité** : H-4 a été commitée en même temps que son résultat, et le seuil « ampleur comparable » de H-3 a été fixé après examen des résultats (EF-05).
- **Trois années seulement**, dont une exceptionnelle (2022) : on ne peut pas en tirer de saisonnalité ni de tendance durable.

## Équipe
Les rôles tournent chaque semaine (sauf chef de projet) ; l'historique est dans `docs/journal.md`.

| Membre | GitHub | Rôle (S52) |
|---|---|---|
| Thikana Mageswaran | @Thikana17 | Cheffe de projet par intérim (D-31) |
| Samuel Sanvee | @Samolo007 | Responsable données et tableau de bord |
| Hafsa Aboulfaid | @aboulfaidhafsa | Responsable dépôt |
| Noé Chauvin | @NoeChv-n | Chef de projet jusqu'au 20/12/2026 |