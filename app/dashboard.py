import sys
from pathlib import Path

import pandas as pd
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
# Streamlit ne connaît que le dossier app/ : on ajoute la racine du dépôt pour trouver src/
sys.path.insert(0, str(RACINE))

from src.indicators import prix_hebdo_par_station  # noqa: E402

CHEMIN_PARQUET = RACINE / "data" / "processed" / "historique_joint_idf.parquet"
COLONNES = ["id_station", "departement", "implantation", "date_releve", "prix_gazole"]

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