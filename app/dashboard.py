import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
# Streamlit ne connaît que le dossier app/ : on ajoute la racine du dépôt pour trouver src/
sys.path.insert(0, str(RACINE))

from src.indicators import (
    ecart_autoroute_hebdo,
    evenements_remise_2022,
    exclure_stations_n,
    prix_hebdo_par_station,
    prix_median_hebdo,
    prix_median_par_commune,
    prix_median_par_departement,
    variations_hebdo_extremes,
)

CHEMIN_PARQUET = RACINE / "data" / "processed" / "historique_joint_idf.parquet"
COLONNES = ["id_station", "departement", "implantation", "date_releve", "prix_gazole"]
DATE_TELECHARGEMENT = "28/10/2026"
SEUIL_STATIONS_A = 5  # D-19 : minimum de stations d'autoroute pour interpréter l'écart

st.set_page_config(page_title="Prix du gazole en Île-de-France", layout="wide")

if not CHEMIN_PARQUET.exists():
    st.error(
        f"Fichier introuvable : {CHEMIN_PARQUET.name}. "
        "Suivre la section « Reproduire l'analyse » du README pour le produire."
    )
    st.stop()


@st.cache_data
def charger_prix_hebdo() -> pd.DataFrame:
    # On ne lit que 5 colonnes pour tenir sur 8 Go de RAM (ET-05)
    historique = pd.read_parquet(CHEMIN_PARQUET, columns=COLONNES)
    return prix_hebdo_par_station(historique)


@st.cache_data
def filtrer_historique(debut, fin, departements):
    historique = pd.read_parquet(CHEMIN_PARQUET, columns=COLONNES + ["ville"])
    dates = pd.to_datetime(historique["date_releve"])
    debut = pd.to_datetime(debut)
    fin_exclue = pd.to_datetime(fin) + pd.Timedelta(days=1)
    return historique.loc[
        (dates >= debut)
        & (dates < fin_exclue)
        & historique["departement"].astype(str).isin(departements)
    ]


@st.cache_data
def kpi_commune_la_moins_chere(debut, fin, departements):
    communes = prix_median_par_commune(filtrer_historique(debut, fin, departements))
    if communes.empty:
        return None
    # Le tableau est trié par prix croissant : la première ligne est la moins chère
    return communes.iloc[0].to_dict()


prix_hebdo = charger_prix_hebdo()
st.title("Prix du gazole en Île-de-France")

# --- Filtres dans la barre latérale (TB-02) ---
st.sidebar.header("Filtres")
premiere_semaine = prix_hebdo["semaine"].min().date()
derniere_semaine = prix_hebdo["semaine"].max().date()
periode = st.sidebar.date_input(
    "Période",
    value=(premiere_semaine, derniere_semaine),
    min_value=premiere_semaine,
    max_value=derniere_semaine,
)
tous_les_departements = sorted(prix_hebdo["departement"].astype(str).unique())
departements_choisis = st.sidebar.multiselect(
    "Départements", tous_les_departements, default=tous_les_departements
)

# Pendant que l'utilisateur clique, la période n'a qu'une date : on attend la seconde
if len(periode) != 2:
    st.info("Choisis une date de début et une date de fin.")
    st.stop()
if not departements_choisis:
    st.warning("Choisis au moins un département.")
    st.stop()

debut, fin = pd.to_datetime(periode[0]), pd.to_datetime(periode[1])
prix_filtre = prix_hebdo[
    (prix_hebdo["semaine"] >= debut)
    & (prix_hebdo["semaine"] <= fin)
    & (prix_hebdo["departement"].astype(str).isin(departements_choisis))
]
st.caption(
    f"Période : du {debut:%d/%m/%Y} au {fin:%d/%m/%Y} · "
    f"{len(prix_filtre)} lignes (station × semaine) après filtres"
)

# --- Indicateurs clés (TB-01) ---
if prix_filtre.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

departements_tuple = tuple(departements_choisis)
commune_moins_chere = kpi_commune_la_moins_chere(debut, fin, departements_tuple)

# Écart autoroute : interprété seulement avec assez de stations d'autoroute (D-19)
stations_sans_n = exclure_stations_n(prix_filtre)
nb_stations_a = stations_sans_n.loc[
    stations_sans_n["implantation"] == "A", "id_station"
].nunique()
nb_stations_r = stations_sans_n.loc[
    stations_sans_n["implantation"] == "R", "id_station"
].nunique()
if nb_stations_a >= SEUIL_STATIONS_A and nb_stations_r > 0:
    ecart_hebdo = ecart_autoroute_hebdo(prix_filtre)
    texte_autoroute = f"{ecart_hebdo['ecart_cts'].median():+.1f} cts/L"
    euros_100l = ecart_hebdo["ecart_euros_100l"].median()
    aide_autoroute = (
        f"Médiane de l'écart autoroute moins route, sur {nb_stations_a} stations "
        "d'autoroute (stations N exclues, ANO-14). "
        f"Soit {euros_100l:+.1f} € pour 100 L de gazole (D-09)."
    )
else:
    texte_autoroute = "—"
    aide_autoroute = (
        f"{nb_stations_a} station(s) d'autoroute dans la sélection : "
        f"il en faut au moins {SEUIL_STATIONS_A} pour interpréter l'écart (D-19)."
    )

# Semaine de plus forte hausse du prix médian dans la période choisie (QA-4.2)
mediane = prix_median_hebdo(prix_filtre).sort_values("semaine")
extremes = variations_hebdo_extremes(mediane, evenements_remise_2022(), nb_extremes=1)
if extremes.empty:
    texte_hausse = "—"
    detail_hausse = None
    aide_hausse = "Il faut au moins deux semaines pour calculer une variation."
else:
    # Les hausses viennent avant les baisses : la première ligne est la plus forte hausse
    hausse = extremes.iloc[0]
    texte_hausse = f"{hausse['variation_cts']:+.1f} cts/L"
    detail_hausse = f"semaine finissant le {hausse['semaine']:%d/%m/%Y}"
    aide_hausse = "Plus forte hausse du prix médian d'une semaine à l'autre."
    if hausse["evenement_coincident"]:
        aide_hausse += f" Coïncide avec : {hausse['evenement_coincident']} (sans prouver un lien)."
    if hausse["peu_de_stations"]:
        aide_hausse += " Semaine avec peu de stations : à lire avec prudence."

col1, col2, col3 = st.columns([2, 1, 1])
if commune_moins_chere is None:
    col1.metric("Commune la moins chère", "—")
else:
    col1.metric(
        "Commune la moins chère",
        commune_moins_chere["ville"],
        f"{commune_moins_chere['ecart_med_reg_cts']:+.1f} cts/L vs médiane de la sélection",
        delta_color="off",
        help=(
            f"{commune_moins_chere['ville']} : prix médian sur "
            f"{commune_moins_chere['nb_stations']} stations. "
            "Seules les communes d'au moins 5 stations sont classées (D-08)."
        ),
    )
col2.metric("Surcoût autoroute", texte_autoroute, help=aide_autoroute)
col3.metric(
    "Plus forte hausse hebdomadaire",
    texte_hausse,
    detail_hausse,
    delta_color="off",
    help=aide_hausse,
)

st.info(
    "Sur 2021-2023, aucun mois ni jour de la semaine ne se détache de façon fiable : "
    "seuls avril (toujours sous la médiane de l'année) et octobre (toujours au-dessus) "
    "gardent le même sens, et trois années ne suffisent pas pour parler de saisonnalité. "
    "Les écarts entre jours de la semaine sont de l'ordre de la précision des prix "
    "publiés (H-4, QA-2.2, QA-2.3)."
)

# --- Graphiques (TB-03, TB-04) ---
SOURCE = (
    "Source : ministère de l'Économie, prix des carburants (historique annuel mis à jour "
    f"le 18/04/2024), Licence Ouverte Etalab 2.0. Données téléchargées le {DATE_TELECHARGEMENT}."
)
couleur = sns.color_palette("viridis", 3)[1]

# Vue d'évolution : prix médian hebdomadaire de la sélection
evolution = prix_median_hebdo(prix_filtre).sort_values("semaine")
premier = evolution["prix_median"].iloc[0]
dernier = evolution["prix_median"].iloc[-1]
fig, ax = plt.subplots(figsize=(10, 4))
sns.lineplot(data=evolution, x="semaine", y="prix_median", color=couleur, ax=ax)
ax.set_title(
    f"Le prix médian du gazole passe de {premier:.2f} à {dernier:.2f} €/L sur la période"
)
ax.set_xlabel("Semaine")
ax.set_ylabel("Prix médian (€/L)")
st.pyplot(fig)
plt.close(fig)
st.caption(SOURCE)

# Vue de comparaison : prix médian par département
par_departement = prix_median_par_departement(prix_filtre).sort_values("prix_median")
if len(par_departement) > 1:
    plus_cher = par_departement.iloc[-1]
    titre = (
        f"Le {plus_cher['departement']} est le département le plus cher, "
        f"{plus_cher['ecart_cts']:.1f} cts/L au-dessus du moins cher"
    )
else:
    titre = f"Prix médian du gazole dans le département {par_departement.iloc[0]['departement']}"
fig, ax = plt.subplots(figsize=(10, 4))
sns.barplot(data=par_departement, x="departement", y="prix_median", color=couleur, ax=ax)
ax.bar_label(ax.containers[0], fmt="%.3f")
ax.set_title(titre)
ax.set_xlabel("Département")
ax.set_ylabel("Prix médian (€/L)")
st.pyplot(fig)
plt.close(fig)
st.caption(SOURCE)

# --- Export des données filtrées (TB-08) ---
st.download_button(
    "Télécharger les données filtrées (CSV)",
    data=prix_filtre.to_csv(index=False).encode("utf-8"),
    file_name="prix_gazole_idf_filtre.csv",
    mime="text/csv",
)

# --- Limites des données (TB-05) ---
st.warning(
    "**Limites à connaître avant de lire les chiffres**\n\n"
    "- **Stations fermées (ANO-13)** : l'historique contient des stations absentes "
    "du flux actuel, donc sans description complète (ville notamment).\n"
    "- **Échelle des prix 2021 (ANO-06)** : les prix de 2021 ont une échelle différente "
    "de celle de 2022 et 2023 et ont été remis à l'échelle avant calcul.\n"
    "- **Remise à la pompe 2022** : elle a changé le 01/04, le 01/09 et le 16/11/2022, "
    "puis pris fin le 01/01/2023. Les variations de prix de 2022 coïncident avec ces "
    "dates, sans qu'on puisse en tirer un lien de cause à effet."
)

# --- Source des données (TB-04) ---
st.caption(
    "Source : ministère de l'Économie, prix des carburants (historique annuel 2021 à 2023, "
    "mis à jour le 18/04/2024, et flux v2), Licence Ouverte Etalab 2.0. "
    f"Téléchargé le {DATE_TELECHARGEMENT}."
)
