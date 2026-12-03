import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

RACINE = Path(__file__).resolve().parent.parent
# Streamlit ne connaît que le dossier app/ : on ajoute la racine du dépôt pour trouver src/
sys.path.insert(0, str(RACINE))

from src.indicators import (  # noqa: E402
    ecart_autoroute_hebdo,
    ecart_mensuel_a_l_annee,
    prix_hebdo_par_station,
    prix_median_hebdo,
    prix_median_par_commune,
    prix_median_par_departement,
)

CHEMIN_PARQUET = RACINE / "data" / "processed" / "historique_joint_idf.parquet"
COLONNES = ["id_station", "departement", "implantation", "date_releve", "prix_gazole"]
DATE_TELECHARGEMENT = "28/10/2026"
MOIS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]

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
    historique = pd.read_parquet(CHEMIN_PARQUET, columns=[*COLONNES, "ville"])
    dates = pd.to_datetime(historique["date_releve"])
    debut = pd.to_datetime(debut)
    fin_exclue = pd.to_datetime(fin) + pd.Timedelta(days=1)
    return historique.loc[
        (dates >= debut)
        & (dates < fin_exclue)
        & historique["departement"].astype(str).isin(departements)
    ]


@st.cache_data
def kpi_ville_la_plus_chere(debut, fin, departements):
    communes = prix_median_par_commune(filtrer_historique(debut, fin, departements))
    if communes.empty:
        return None
    # Le tableau est trié par prix croissant : la dernière ligne est la plus chère
    return communes.iloc[-1].to_dict()


@st.cache_data
def kpi_mois_avantageux(debut, fin, departements):
    debut = pd.to_datetime(debut)
    fin = pd.to_datetime(fin)
    # L'écart mensuel est calculé par rapport à la médiane de l'année entière.
    historique = filtrer_historique(
        pd.Timestamp(debut.year, 1, 1),
        pd.Timestamp(fin.year, 12, 31),
        departements,
    )
    if historique.empty:
        return None

    ecarts = ecart_mensuel_a_l_annee(historique)
    debut_mois = pd.to_datetime(
        dict(year=ecarts["annee"], month=ecarts["mois"], day=1)
    )
    fin_mois = debut_mois + pd.offsets.MonthEnd(0)
    ecarts = ecarts.loc[(debut_mois <= fin) & (fin_mois >= debut)]
    if ecarts.empty:
        return None
    return ecarts.loc[ecarts["ecart_cts"].idxmin()].to_dict()


prix_hebdo = charger_prix_hebdo()
st.title("Prix du gazole en Île-de-France, 2021 à 2023")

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
st.caption(f"{len(prix_filtre)} lignes (station × semaine) après filtres")
# --- Indicateurs clés (TB-01) ---
if prix_filtre.empty:
    st.warning("Aucune donnée pour ces filtres.")
    st.stop()

departements_tuple = tuple(departements_choisis)
ville_chere = kpi_ville_la_plus_chere(debut, fin, departements_tuple)
mois_avantageux = kpi_mois_avantageux(debut, fin, departements_tuple)

# Sans station A et R dans la sélection, l'écart autoroute n'existe pas
if {"A", "R"} <= set(prix_filtre["implantation"]):
    ecart_autoroute = ecart_autoroute_hebdo(prix_filtre)["ecart_cts"].median()
    texte_autoroute = f"{ecart_autoroute:+.1f} cts/L"
else:
    texte_autoroute = "—"

prix_2022 = prix_hebdo[
    (prix_hebdo["semaine"].dt.year == 2022)
    & prix_hebdo["departement"].astype(str).isin(departements_choisis)
]
if prix_2022.empty:
    texte_2022 = "—"
else:
    mediane_2022 = prix_median_hebdo(prix_2022).sort_values("semaine")
    variation_2022 = (
        mediane_2022["prix_median"].iloc[-1] - mediane_2022["prix_median"].iloc[0]
    ) * 100
    texte_2022 = f"{variation_2022:+.1f} cts/L"

col1, col2, col3, col4 = st.columns(4)
if ville_chere is None:
    col1.metric("Ville la plus chère", "—")
else:
    col1.metric(
        "Ville la plus chère",
        ville_chere["ville"],
        f"{ville_chere['ecart_med_reg_cts']:+.1f} cts/L vs médiane régionale",
        delta_color="off",
        help="Communes avec au moins 5 stations (D-08). Prix médian de la commune.",
    )
if mois_avantageux is None:
    col2.metric("Mois le plus avantageux", "—")
else:
    col2.metric(
        "Mois le plus avantageux",
        MOIS[int(mois_avantageux["mois"]) - 1],
        f"{mois_avantageux['ecart_cts']:+.1f} cts/L vs médiane de l'année",
        delta_color="off",
        help="Mois dont le prix médian est le plus bas par rapport à celui de son année.",
    )
col3.metric(
    "Surcoût autoroute",
    texte_autoroute,
    help="Médiane de l'écart autoroute moins route, en cts/L (stations N exclues, ANO-14).",
)
col4.metric(
    "Variation du prix en 2022",
    texte_2022,
    help="Dernière semaine de 2022 moins première, en cts/L. Coïncide avec les dates de la remise, sans prouver un lien.",
)

# --- Graphiques (TB-03, TB-04) ---
SOURCE = "Source : ministère de l'Économie, prix des carburants, Licence Ouverte Etalab 2.0."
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
    "Source : ministère de l'Économie, prix des carburants (historique annuel 2021 à 2023 "
    f"et flux v2), Licence Ouverte Etalab 2.0. Téléchargé le {DATE_TELECHARGEMENT}."
)