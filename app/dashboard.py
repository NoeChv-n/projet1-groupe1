import io
import json
import math
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

RACINE = Path(__file__).resolve().parent.parent
# Streamlit ne connaît que le dossier app/ : on ajoute la racine du dépôt pour trouver src/
sys.path.insert(0, str(RACINE))

from src.indicators import (
    comparer_profils_mensuels,
    ecart_autoroute_hebdo,
    ecart_autoroute_par_departement,
    ecart_autoroute_par_periode,
    ecart_mensuel_a_l_annee,
    evenements_chocs_2022,
    evenements_remise_2022,
    exclure_stations_n,
    prix_hebdo_par_station,
    prix_median_hebdo,
    prix_median_par_commune,
    prix_median_par_departement,
)

# Noms officiels des 8 départements d'Île-de-France (légende des cartes)
NOMS_DEPARTEMENTS = {
    "75": "Paris", "77": "Seine-et-Marne", "78": "Yvelines", "91": "Essonne",
    "92": "Hauts-de-Seine", "93": "Seine-Saint-Denis", "94": "Val-de-Marne",
    "95": "Val-d'Oise",
}
CHEMIN_PARQUET = RACINE / "data" / "processed" / "historique_joint_idf.parquet"
# Contours des 8 départements : source externe ajoutée à la demande de Noé (CDC §3 : accord
# du commanditaire à obtenir), citée dans les cartes, la légende et le README
CHEMIN_CONTOURS = RACINE / "data" / "external" / "departements_idf.geojson"
COLONNES = ["id_station", "departement", "implantation", "date_releve", "prix_gazole"]
DATE_TELECHARGEMENT = "28/10/2026"
SEUIL_STATIONS_A = 5  # D-19 : minimum de stations d'autoroute pour interpréter l'écart
NB_COMMUNES = 5  # taille du classement des communes (QA-1.2)
HAUTEUR_LIGNE = 28  # lignes de tableau plus serrées que les 35 px par défaut
NOMS_MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
# §13 du CDC : producteur et date de dernière mise à jour visibles dans le tableau de bord
SOURCE = (
    "Source : ministère de l'Économie, prix des carburants (historique annuel mis à jour "
    f"le 18/04/2024), Licence Ouverte Etalab 2.0, téléchargé le {DATE_TELECHARGEMENT}"
)
# Pleine largeur de page : à 12 pouces, les tailles de texte (en pt) restent réelles à l'écran
TAILLE_COURBE = (12, 5)
TAILLE_BARRES = (12, 4.5)
# Version plus courte pour les cartes : elles n'occupent qu'une demi-largeur
SOURCE_CARTE = (
    "Source : ministère de l'Économie (prix des carburants, MAJ 18/04/2024)\n"
    f"Licence Etalab 2.0, téléchargé le {DATE_TELECHARGEMENT}\n"
    "Contours : IGN, Admin Express COG 2018 (france-geojson), Licence Ouverte"
)
TAILLE_CARTE = (7, 5.6)
# Petits départements : leur code est écrit plus petit pour tenir dans leur contour
PETITS_DEPARTEMENTS = ("75", "92", "93", "94")
# Le centre moyen des sommets tombe sur la frontière du 75 et du 92 (le 92 entoure Paris) :
# on place ces deux codes à la main, à l'intérieur de leur département
LETTRES_COMMUNES = "abcde"  # une lettre par commune classée (5 au plus)
POSITIONS_CODES = {"75": (2.33, 48.857), "92": (2.245, 48.812), "94": (2.525, 48.765)}
# Les données commencent le vendredi 01/01/2021 : la semaine du dimanche 03/01 n'a que 3 jours
# (460 stations, contre 771 la semaine suivante). Le notebook part de la première semaine entière.
SEMAINE_PARTIELLE = pd.Timestamp("2021-01-03")
# Version courte, écrite dans chaque graphique ; la version complète est dans « Détails »
SOURCE_GRAPHIQUE = (
    "Source : ministère de l'Économie, prix des carburants (mis à jour le 18/04/2024)\n"
    f"Licence Ouverte Etalab 2.0, téléchargé le {DATE_TELECHARGEMENT}"
)

st.set_page_config(page_title="Prix du gazole en Île-de-France", layout="wide")

# Streamlit laisse une grande marge en haut de page : on la réduit pour gagner un écran
st.markdown(
    "<style>.block-container {padding-top: 3rem; padding-bottom: 0.5rem;}"
    "h1 {font-size: 1.8rem !important; padding: 0 !important;}</style>",
    unsafe_allow_html=True,
)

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
    # Même grille que prix_hebdo_par_station : chaque relevé est rattaché au dimanche
    # qui termine sa semaine, et on filtre sur ce dimanche. Toutes les vues portent
    # ainsi sur les mêmes semaines entières.
    semaine = (
        pd.to_datetime(historique["date_releve"])
        .dt.to_period("W-SUN")
        .dt.end_time.dt.normalize()
    )
    return historique.loc[
        (semaine >= pd.to_datetime(debut))
        & (semaine <= pd.to_datetime(fin))
        & historique["departement"].astype(str).isin(departements)
    ]


@st.cache_data
def positions_stations():
    # Une ligne par station : on ne lit que 5 colonnes (ET-05)
    stations = pd.read_parquet(
        CHEMIN_PARQUET,
        columns=["id_station", "departement", "ville", "latitude", "longitude"],
    )
    stations = stations.drop_duplicates(subset=["id_station"], keep="last")
    # Même règle que prix_median_par_commune : une station parisienne sans ville est à Paris
    masque_paris = (stations["departement"].astype(str) == "75") & stations["ville"].isna()
    stations.loc[masque_paris, "ville"] = "Paris"
    stations["departement"] = stations["departement"].astype(str)
    return stations


@st.cache_data
def charger_contours():
    # Un GeoJSON est un fichier JSON : le module json de la bibliothèque standard suffit
    with open(CHEMIN_CONTOURS, encoding="utf-8") as fichier:
        return json.load(fichier)["features"]


@st.cache_data
def classement_communes(debut, fin, departements):
    return prix_median_par_commune(filtrer_historique(debut, fin, departements))


@st.cache_data
def ecarts_mensuels_filtres(debut, fin, departements):
    # Réutilise filtrer_historique (déjà en cache) : pas de seconde lecture du Parquet
    ecarts = ecart_mensuel_a_l_annee(filtrer_historique(debut, fin, departements))
    # La semaine du 02/01/2022 contient des relevés de fin décembre 2021 : sans ce filtre,
    # « 2021 » apparaîtrait comme une année d'un seul mois (ANO-17). On ne compare pas
    # une année à partir d'un seul mois.
    mois_par_annee = ecarts.groupby("annee")["mois"].transform("nunique")
    return ecarts[mois_par_annee >= 2]


def carte_kpi(colonne, titre, valeur, lignes):
    """Carte encadrée : titre, grande valeur, puis lignes de contexte visibles."""
    with colonne.container(border=True):
        contexte = "<br>".join(lignes)
        st.markdown(
            f"<div style='font-size:1rem;font-weight:600'>{titre}</div>"
            f"<div style='font-size:2.4rem;font-weight:700;line-height:1.3'>{valeur}</div>"
            f"<div style='font-size:1rem;line-height:1.4'>{contexte}</div>",
            unsafe_allow_html=True,
        )


def style_graphique(fig, ax, source):
    """Fond transparent, texte de la couleur du thème : contraste suffisant (CDC §13).

    La source est écrite dans l'image (TB-04) : elle reste attachée au graphique
    s'il est copié dans le support de soutenance.
    """
    couleur_texte = "#111111"
    fig.patch.set_alpha(0)
    ax.set_facecolor("none")
    ax.title.set_color(couleur_texte)
    ax.title.set_fontsize(14)
    ax.xaxis.label.set_color(couleur_texte)
    ax.yaxis.label.set_color(couleur_texte)
    ax.xaxis.label.set_fontsize(12)
    ax.yaxis.label.set_fontsize(12)
    ax.tick_params(colors=couleur_texte, labelsize=11)
    for bord in ax.spines.values():
        bord.set_color(couleur_texte)
    # On réserve une bande en bas de la figure pour la source, sous le nom de l'axe x
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.text(0.01, 0.01, source, fontsize=10, color=couleur_texte, ha="left", va="bottom")


def afficher_graphique(fig):
    """Image à taille fixe : st.pyplot recadrerait la figure et réduirait le texte."""
    tampon = io.BytesIO()
    fig.savefig(tampon, format="png", dpi=200)
    plt.close(fig)
    st.image(tampon, width="stretch")


def fr(nombre, decimales=1, signe=False):
    """Nombre au format français : virgule décimale, espace pour les milliers."""
    texte = f"{nombre:{'+' if signe else ''},.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",")


def euros(ecart_cts, volume):
    # D-09 : écart en € = écart en cts/L × volume en litres / 100
    montant = abs(ecart_cts) * volume / 100
    # Centimes utiles pour 100 L, inutiles pour des milliers de litres
    return f"{fr(montant, 2 if montant < 100 else 0)} € pour {fr(volume, 0)} L"


prix_hebdo = charger_prix_hebdo()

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
volume = st.sidebar.number_input(
    "Volume pour les montants en € (L)",
    min_value=1,
    value=100,
    step=100,
    help="100 L par défaut (D-09). Saisir par exemple la consommation annuelle d'un camion.",
)

if len(periode) != 2:
    st.info("Choisissez une date de début et une date de fin.")
    st.stop()
if not departements_choisis:
    st.warning("Choisissez au moins un département.")
    st.stop()

debut, fin = pd.to_datetime(periode[0]), pd.to_datetime(periode[1])
prix_filtre = prix_hebdo[
    (prix_hebdo["semaine"] >= debut)
    & (prix_hebdo["semaine"] <= fin)
    & (prix_hebdo["departement"].astype(str).isin(departements_choisis))
]
if prix_filtre.empty:
    st.warning(
        "Aucune donnée pour ces filtres. Les prix sont regroupés par semaine, datée du "
        "dimanche : la période doit contenir au moins un dimanche."
    )
    st.stop()

# --- Calculs ---
par_departement = prix_median_par_departement(prix_filtre).sort_values("prix_median")
moins_cher = par_departement.iloc[0]
plus_cher = par_departement.iloc[-1]

stations_sans_n = exclure_stations_n(prix_filtre)
nb_stations_a = stations_sans_n.loc[stations_sans_n["implantation"] == "A", "id_station"].nunique()
nb_stations_r = stations_sans_n.loc[stations_sans_n["implantation"] == "R", "id_station"].nunique()
autoroute_ok = nb_stations_a >= SEUIL_STATIONS_A and nb_stations_r > 0
if autoroute_ok:
    ecart_hebdo = ecart_autoroute_hebdo(prix_filtre)
    surcout_cts = ecart_hebdo["ecart_cts"].median()

mediane = prix_median_hebdo(prix_filtre).sort_values("semaine")
# La semaine du 01 au 03/01/2021 n'a que 3 jours : on part de la première semaine entière
if len(mediane) > 1:
    mediane = mediane[mediane["semaine"] != SEMAINE_PARTIELLE]
pic = mediane.loc[mediane["prix_median"].idxmax()]
evenements = evenements_remise_2022()

# Écarts mensuels (QA-2.1, QA-2.2) : calculés ici car « À retenir » et « Quand » les utilisent
ecarts_mensuels = ecarts_mensuels_filtres(debut, fin, tuple(departements_choisis))
mois_au_dessus = []
mois_en_dessous = []
nb_annees = 0
if not ecarts_mensuels.empty:
    profils = comparer_profils_mensuels(ecarts_mensuels)
    colonnes_hors_annees = ("mois", "nb_annees_au_dessus")
    annees = [colonne for colonne in profils.columns if colonne not in colonnes_hors_annees]
    nb_annees = len(annees)
    # Un mois peut manquer certaines années si la période est filtrée : on compte les années
    # où il existe, sinon « 0 année au-dessus » ferait croire qu'il est toujours en dessous
    profils["nb_annees_mesurees"] = profils[annees].notna().sum(axis=1)
    comparable = profils["nb_annees_mesurees"] >= 2
    constant_au_dessus = profils["nb_annees_au_dessus"] == profils["nb_annees_mesurees"]
    constant_en_dessous = profils["nb_annees_au_dessus"] == 0
    # QA-2.2 : seuls les mois qui gardent le même sens chaque année sont signalés
    numeros_au_dessus = profils.loc[comparable & constant_au_dessus, "mois"]
    numeros_en_dessous = profils.loc[comparable & constant_en_dessous, "mois"]
    mois_au_dessus = [NOMS_MOIS[int(numero) - 1] for numero in numeros_au_dessus]
    mois_en_dessous = [NOMS_MOIS[int(numero) - 1] for numero in numeros_en_dessous]


def liste_mois(noms):
    return " et ".join(noms) if len(noms) <= 2 else ", ".join(noms[:-1]) + " et " + noms[-1]


# QA-2.2 (03_analyse) : le profil mensuel ne se retrouve pas d'une année sur l'autre ;
# seuls quelques mois gardent le même sens, et trois années ne suffisent pas pour conclure
if nb_annees < 2:
    phrase_quand = "une seule année dans la sélection : pas de comparaison d'une année à l'autre"
else:
    phrase_quand = "le profil mensuel ne se retrouve pas d'une année sur l'autre"
    if mois_au_dessus or mois_en_dessous:
        morceaux = []
        if mois_au_dessus:
            morceaux.append(f"{liste_mois(mois_au_dessus)} (au-dessus de la médiane de l'année)")
        if mois_en_dessous:
            morceaux.append(f"{liste_mois(mois_en_dessous)} (en dessous)")
        phrase_quand += (
            f" ; seuls {' et '.join(morceaux)} gardent le même sens chaque année, "
            f"et {nb_annees} années ne suffisent pas pour parler de saisonnalité"
        )
    else:
        phrase_quand += " ; aucun mois ne garde le même sens chaque année"

# --- En-tête et synthèse ---
st.title("Prix du gazole en Île-de-France")

# --- Chiffres clés : une carte par question du commanditaire (TB-01) ---
col_ou, col_quand, col_autoroute, col_choc = st.columns(4)

if len(par_departement) > 1:
    titre_ou = "Où : département le moins cher"
    contexte_ou = (
        f"{fr(plus_cher['ecart_cts'])} cts/L de moins que le {plus_cher['departement']}"
    )
else:
    titre_ou = "Où : département choisi"
    contexte_ou = "un seul département sélectionné"
prix_ou = f"{fr(moins_cher['prix_median'], 3)} €/L"
carte_kpi(col_ou, titre_ou, moins_cher["departement"], [prix_ou, contexte_ou])

# Une seule année ne permet aucune comparaison : on affiche « — » plutôt que 0
valeur_quand, contexte_quand = "—", "il faut au moins deux années"
if nb_annees >= 2:
    valeur_quand = f"{len(mois_au_dessus) + len(mois_en_dessous)} mois"
    contexte_quand = f"du même côté de la médiane sur {nb_annees} années"
carte_kpi(col_quand, "Quand : mois réguliers", valeur_quand, [contexte_quand])

valeur_autoroute, contexte_autoroute = "—", "pas assez de stations (D-19)"
if autoroute_ok:
    valeur_autoroute = f"{fr(surcout_cts, signe=True)} cts/L"
    contexte_autoroute = f"soit {euros(surcout_cts, volume)}"
carte_kpi(col_autoroute, "Autoroute : surcoût médian", valeur_autoroute, [contexte_autoroute])

valeur_choc = f"{fr(pic['prix_median'], 2)} €/L"
carte_kpi(col_choc, "Choc : prix au plus haut", valeur_choc, [f"le {pic['semaine']:%d/%m/%Y}"])

# Une ligne par question du commanditaire, dans l'ordre de la page : quand, où, autoroute, choc.
# Les valeurs sont calculées sur les filtres ; seule la mention des jours de la semaine
# (QA-2.3) est fixe, car ce calcul n'est pas filtré
lignes_synthese = [
    (
        f"- **Quand** : {phrase_quand} ; les écarts entre jours de la semaine "
        "(±0,3 ct/L sur 2021-2023) ne permettent pas de conclure."
    )
]
if len(par_departement) > 1:
    lignes_synthese.append(
        f"- **Où** : le {moins_cher['departement']} est le moins cher "
        f"({fr(moins_cher['prix_median'], 3)} €/L) et le {plus_cher['departement']} le plus "
        f"cher ({fr(plus_cher['prix_median'], 3)} €/L), soit {fr(plus_cher['ecart_cts'])} cts/L "
        f"d'écart ({euros(plus_cher['ecart_cts'], volume)})."
    )
if autoroute_ok:
    lignes_synthese.append(
        f"- **Autoroute** : {fr(surcout_cts, signe=True)} cts/L de surcoût médian, "
        f"soit {euros(surcout_cts, volume)}."
    )
lignes_synthese.append(
    f"- **Choc** : prix médian au plus haut à {fr(pic['prix_median'], 2)} €/L "
    f"le {pic['semaine']:%d/%m/%y} ; sur 2021-2023, les 4 changements de remise coïncident "
    "avec une variation du prix de même sens, et le prix reste en 2023 proche de son niveau "
    "de 2022 (1,865 contre 1,895 €/L)."
)
st.sidebar.caption(
    "Filtre par semaines entières, datées du dimanche : "
    f"du {prix_filtre['semaine'].min():%d/%m/%Y} au {prix_filtre['semaine'].max():%d/%m/%Y} · "
    f"{len(departements_choisis)} département(s) · "
    f"{prix_filtre['id_station'].nunique()} stations"
)

# --- Quand : écart entre les mois, calculé sur les filtres (H-4, QA-2.1, QA-2.2, QA-2.3) ---
if ecarts_mensuels.empty:
    st.subheader("Quand : pas assez de données pour comparer les mois")
else:
    # Titre court : la phrase complète est dans « À retenir », en bas de page
    st.subheader(f"Quand : {phrase_quand.split(' ; ')[0]}")
    plus_haut = ecarts_mensuels.loc[ecarts_mensuels["ecart_cts"].idxmax()]
    plus_bas = ecarts_mensuels.loc[ecarts_mensuels["ecart_cts"].idxmin()]
    col_haut, col_bas, col_stables = st.columns(3)
    col_haut.metric(
        "Plus fort écart au-dessus de la médiane de l'année",
        f"{fr(plus_haut['ecart_cts'], signe=True)} cts/L",
        help=f"{NOMS_MOIS[int(plus_haut['mois']) - 1]} {int(plus_haut['annee'])} (QA-2.1).",
    )
    col_bas.metric(
        "Plus fort écart en dessous de la médiane de l'année",
        f"{fr(plus_bas['ecart_cts'], signe=True)} cts/L",
        help=f"{NOMS_MOIS[int(plus_bas['mois']) - 1]} {int(plus_bas['annee'])} (QA-2.1).",
    )
    col_stables.metric(
        "Mois qui gardent le même sens chaque année",
        str(len(mois_au_dessus) + len(mois_en_dessous)),
        help="Au-dessus ou en dessous de la médiane de l'année toutes les années (QA-2.2).",
    )

    ecarts_mensuels = ecarts_mensuels.sort_values(["mois", "annee"])
    ecarts_mensuels["nom_mois"] = ecarts_mensuels["mois"].map(
        dict(zip(range(1, 13), NOMS_MOIS))
    )
    ordre_mois = [nom for nom in NOMS_MOIS if nom in ecarts_mensuels["nom_mois"].values]
    fig, ax = plt.subplots(figsize=TAILLE_BARRES)
    sns.barplot(
        data=ecarts_mensuels, x="nom_mois", y="ecart_cts", hue="annee",
        order=ordre_mois, palette="colorblind", ax=ax,
    )
    ax.axhline(0, color="grey", linewidth=0.8)
    # QA-2.2 : seule 2021 suit la hausse de l'année ; en 2022 les mois partent dans tous
    # les sens et en 2023 le prix est au plus bas de mai à juillet
    suite_titre = " : ils ne se répètent pas d'une année à l'autre" if nb_annees >= 2 else ""
    ax.set_title(
        f"Les écarts mensuels vont de {fr(plus_bas['ecart_cts'], signe=True)} à "
        f"{fr(plus_haut['ecart_cts'], signe=True)} cts/L{suite_titre}"
    )
    ax.set_xlabel("Mois")
    ax.set_ylabel("Écart au prix médian de l'année (cts/L)")
    ax.legend(title="Année")
    style_graphique(fig, ax, SOURCE_GRAPHIQUE)
    afficher_graphique(fig)
    st.caption(
        "Les barres et les métriques suivent les filtres. Sur 2021-2023 sans filtre : les "
        "écarts entre jours de la semaine (±0,3 ct/L) sont de l'ordre de la précision des "
        "prix publiés, les données ne permettent pas de conclure (QA-2.3). "
        "H-4 (juillet et août plus chers) : infirmée sur 2021-2023 sans filtre, juillet "
        "au-dessus de la médiane de l'année 1 fois sur 3, août 2 fois sur 3."
    )

# --- Où : classement visuel des communes (QA-1.1, QA-1.2, QA-3.3) ---
communes = classement_communes(debut, fin, tuple(departements_choisis))
moins_cheres = communes.head(NB_COMMUNES).reset_index(drop=True)
plus_cheres = communes.tail(NB_COMMUNES).iloc[::-1].reset_index(drop=True)
st.subheader("Où les prix sont-ils les plus bas et les plus élevés ?")
if len(par_departement) > 1:
    col_dep_moins, col_dep_plus = st.columns(2)
    carte_kpi(
        col_dep_moins,
        "Département le moins cher",
        f"{moins_cher['departement']}",
        [
            (
                f"{fr(moins_cher['prix_median'], 3)} €/L · "
                f"{moins_cher['nb_stations']} stations"
            )
        ],
    )
    carte_kpi(
        col_dep_plus,
        "Département le plus cher",
        f"{plus_cher['departement']}",
        [
            (
                f"{fr(plus_cher['prix_median'], 3)} €/L · "
                f"{plus_cher['nb_stations']} stations"
            ),
            (
                f"{fr(plus_cher['ecart_cts'])} cts/L de plus que le "
                f"{moins_cher['departement']}"
            ),
            f"soit {euros(plus_cher['ecart_cts'], volume)} d'écart",
        ],
    )
else:
    st.info("Choisissez plusieurs départements pour comparer.")

st.markdown(
    f"Communes avec au moins 5 stations (D-08) · "
    f"{len(communes)} commune(s) classée(s)"
)
if communes.empty:
    st.info("Aucune commune ne compte au moins 5 stations pour les filtres sélectionnés.")

# --- Où : positions des communes sur les contours des départements ---
# Prix médian par station sur les semaines filtrées : on part des prix hebdomadaires,
# jamais des relevés bruts, pour qu'une station très relevée ne pèse pas plus qu'une autre
prix_par_station = (
    prix_filtre.groupby("id_station")
    .agg(prix_median=("prix_hebdo", "median"))
    .reset_index()
)
stations_carte = prix_par_station.merge(
    positions_stations(), on="id_station", how="inner", validate="one_to_one"
).dropna(subset=["latitude", "longitude"])
nb_sans_position = len(prix_par_station) - len(stations_carte)


def limites_ile_de_france(contours):
    """Limites (x, y) en degrés de toute l'Île-de-France, avec une petite marge."""
    # Les 8 départements du fichier sont des polygones simples : coordinates[0] est leur bord
    xs = [point[0] for contour in contours for point in contour["geometry"]["coordinates"][0]]
    ys = [point[1] for contour in contours for point in contour["geometry"]["coordinates"][0]]
    marge = 0.05
    return (min(xs) - marge, max(xs) + marge), (min(ys) - marge, max(ys) + marge)


def dans_polygone(x, y, xs, ys):
    """Vrai si le point (x, y) est à l'intérieur du polygone (méthode du rayon horizontal)."""
    dedans = False
    for i in range(len(xs)):
        suivant = (i + 1) % len(xs)
        # Le rayon vers la droite coupe le côté [i, suivant] : on bascule dedans / dehors
        if (ys[i] > y) != (ys[suivant] > y):
            x_coupe = xs[i] + (y - ys[i]) * (xs[suivant] - xs[i]) / (ys[suivant] - ys[i])
            if x_coupe > x:
                dedans = not dedans
    return dedans


def distance_au_bord(x, y, xs, ys):
    """Plus petite distance entre le point et les côtés du polygone (latitude comptée ×1,5)."""
    plus_petite = 99
    for i in range(len(xs)):
        suivant = (i + 1) % len(xs)
        dx = xs[suivant] - xs[i]
        dy = (ys[suivant] - ys[i]) * 1.5
        longueur_carree = dx ** 2 + dy ** 2
        # Projection du point sur le côté, ramenée entre 0 et 1 pour rester sur le segment
        t = 0
        if longueur_carree > 0:
            t = ((x - xs[i]) * dx + (y - ys[i]) * 1.5 * dy) / longueur_carree
            t = max(0, min(1, t))
        distance = ((x - xs[i] - t * dx) ** 2 + ((y - ys[i]) * 1.5 - t * dy) ** 2) ** 0.5
        plus_petite = min(plus_petite, distance)
    return plus_petite


def distance_ecran(point_a, point_b):
    """Distance entre deux points (x, y), avec la latitude comptée 1,5 fois plus."""
    return ((point_a[0] - point_b[0]) ** 2 + ((point_a[1] - point_b[1]) * 1.5) ** 2) ** 0.5


def placer_lettres(points, departements, contours_xy, codes, distance_min, marges):
    """Place le marqueur de chaque commune sur sa position, ou le plus près possible.

    Un marqueur reste dans son département, loin des frontières (marges, de la plus stricte à
    la plus souple), des codes (x, y, zone à laisser libre) et des autres marqueurs
    (distance_min). Les communes isolées sont placées en premier : elles gardent leur
    position exacte."""
    isolement = [
        min([distance_ecran(point, autre) for autre in points if autre != point] or [9])
        for point in points
    ]
    ordre = sorted(range(len(points)), key=lambda i: -isolement[i])
    posees = {}
    for i in ordre:
        x_commune, y_commune = points[i]
        xs, ys = contours_xy[departements[i]]
        # Lettres déjà posées, et position exacte de celles qui restent à poser
        autres = [posees[j] for j in posees]
        autres += [points[j] for j in ordre if j not in posees and j != i]
        meilleur = None
        # Passes de plus en plus souples, jusqu'à n'importe où si le département est minuscule
        for marge in marges:
            for rayon in [k * 0.03 for k in range(22)]:
                meilleure_distance_bord = -1
                for angle in range(0, 360, 20):
                    direction = math.radians(angle)
                    x = x_commune + rayon * math.cos(direction)
                    y = y_commune + rayon * math.sin(direction) / 1.5
                    if any(distance_ecran((x, y), autre) < distance_min for autre in autres):
                        continue
                    if any(distance_ecran((x, y), code[:2]) < code[2] for code in codes):
                        continue
                    distance_bord = distance_au_bord(x, y, xs, ys)
                    if marge is not None and not (
                        dans_polygone(x, y, xs, ys) and distance_bord > marge
                    ):
                        continue
                    # À distance égale de la commune, on garde le point le plus loin du bord
                    if distance_bord > meilleure_distance_bord:
                        meilleur = (x, y)
                        meilleure_distance_bord = distance_bord
                if meilleur:
                    break
            if meilleur:
                break
        posees[i] = meilleur or points[i]
    return [posees[i] for i in range(len(points))]


def preparer_contours(contours):
    """Contour (xs, ys) de chaque département et position de son code sur la carte."""
    contours_xy = {}
    centres = {}
    for contour in contours:
        code = contour["properties"]["code"]
        xs = [point[0] for point in contour["geometry"]["coordinates"][0]]
        ys = [point[1] for point in contour["geometry"]["coordinates"][0]]
        contours_xy[code] = (xs, ys)
        # Moyenne des sommets du contour : un centre approximatif, suffisant pour un code
        centres[code] = (sum(xs) / len(xs), sum(ys) / len(ys))
    # Le centre moyen tombe sur la frontière du 75 et du 92 (le 92 entoure Paris) :
    # on place ces deux codes à la main, à l'intérieur de leur département
    centres.update(POSITIONS_CODES)
    return contours_xy, centres


def tracer_carte_departements(prix_par_departement, titre, contours):
    """Carte de l'Île-de-France : chaque département coloré selon son prix médian."""
    # Carte plus grande : les prix des petits départements doivent rester lisibles
    fig, ax = plt.subplots(figsize=(11, 8))
    limites_x, limites_y = limites_ile_de_france(contours)
    contours_xy, centres = preparer_contours(contours)
    prix_min = min(prix_par_departement.values())
    prix_max = max(prix_par_departement.values())
    palette = plt.get_cmap("viridis")  # lisible en cas de daltonisme
    for code, (xs, ys) in contours_xy.items():
        taille = 10 if code in PETITS_DEPARTEMENTS else 13
        if code == "92":
            taille = 8  # le 92 est un croissant étroit : son texte doit rester dans le contour
        if code in prix_par_departement:
            # Position du prix entre le moins cher (0) et le plus cher (1)
            position = 0.5
            if prix_max > prix_min:
                position = (prix_par_departement[code] - prix_min) / (prix_max - prix_min)
            rouge, vert, bleu, _ = palette(position)
            fond = (rouge, vert, bleu)
            # Texte noir sur un fond clair, blanc sur un fond sombre
            clair = 0.299 * rouge + 0.587 * vert + 0.114 * bleu > 0.5
            couleur_texte = "#111111" if clair else "white"
            # Le code se distingue du prix : rouge vif sur fond sombre, rouge foncé sur fond clair
            couleur_code = "#9B0000" if clair else "#FF6B6B"
            prix = fr(prix_par_departement[code], 3)
        else:
            # Un département exclu par le filtre reste visible, mais en gris très clair
            fond, couleur_texte, prix = "#F2F2F2", "#777777", ""
            couleur_code = "#777777"
        ax.fill(xs, ys, color=fond, zorder=1)
        ax.plot(xs, ys, color="#222222", linewidth=1.8, zorder=2)
        x_code, y_code = centres[code]
        # Le code au-dessus, le prix dessous : décalage en points pour que le bloc reste centré
        ax.annotate(
            code, (x_code, y_code), xytext=(0, taille * 0.6), textcoords="offset points",
            ha="center", va="center", fontsize=taille, fontweight="bold",
            color=couleur_code, zorder=3,
        )
        # Prix un peu plus petit que le code ; encore plus petit dans la petite couronne
        taille_prix = taille - 2 if code in PETITS_DEPARTEMENTS else taille - 1
        if prix:
            ax.annotate(
                prix, (x_code, y_code), xytext=(0, -taille * 0.6), textcoords="offset points",
                ha="center", va="center", fontsize=taille_prix, color=couleur_texte, zorder=3,
            )
    if prix_max > prix_min:
        echelle = plt.cm.ScalarMappable(norm=plt.Normalize(prix_min, prix_max), cmap=palette)
        barre = fig.colorbar(echelle, ax=ax, shrink=0.75, pad=0.02)
        barre.set_label("Prix médian du gazole (€/L)")
        graduations = [prix_min, (prix_min + prix_max) / 2, prix_max]
        barre.set_ticks(graduations)
        barre.set_ticklabels([fr(valeur, 3) for valeur in graduations])
    ax.set_aspect(1.5)  # 1° de longitude est plus court que 1° de latitude à 49° N
    ax.set_xlim(limites_x)
    ax.set_ylim(limites_y)
    ax.set_title(titre, fontsize=12)
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    style_graphique(fig, ax, SOURCE_CARTE)
    ax.title.set_fontsize(12)
    return fig


def tracer_carte_communes(lot, titre, contours, departements_affiches):
    """Carte de l'Île-de-France : contours des départements et marqueurs des communes."""
    fig, ax = plt.subplots(figsize=TAILLE_CARTE)
    limites_x, limites_y = limites_ile_de_france(contours)
    contours_xy, centres = preparer_contours(contours)
    points = list(zip(lot["longitude"], lot["latitude"]))
    # Zone à laisser libre autour de chaque code : plus large pour un code en grand
    zones_codes = [
        (x, y, 0.075 if code in PETITS_DEPARTEMENTS else 0.17) for code, (x, y) in centres.items()
    ]
    # Marges par rapport aux frontières, de la plus stricte à la plus souple
    marges = (0.08, 0.07, 0.06, 0.05, 0.04, 0.02, 0, None)
    positions = placer_lettres(
        points, list(lot["departement"]), contours_xy, zones_codes, 0.18, marges
    )
    for code, (xs, ys) in contours_xy.items():
        # Un département exclu par le filtre reste visible, mais en gris très clair
        fond = "#DCE6EF" if code in departements_affiches else "#F2F2F2"
        ax.fill(xs, ys, color=fond, zorder=1)
        ax.plot(xs, ys, color="#222222", linewidth=1.8, zorder=2)
        # Code plus petit pour les petits départements, pour qu'il reste dans leur contour
        taille_code = 8 if code in PETITS_DEPARTEMENTS else 12
        ax.text(
            centres[code][0], centres[code][1], code, ha="center", va="center",
            fontsize=taille_code, fontweight="bold", color="#333333", zorder=2,
        )
    # Gros marqueur rouge foncé avec sa lettre en blanc : a est la commune la moins chère
    for position, lettre in zip(positions, LETTRES_COMMUNES):
        ax.scatter(
            position[0], position[1], s=330, color="#C00000", edgecolor="white",
            linewidth=1.5, zorder=5,
        )
        ax.text(
            position[0], position[1], lettre, ha="center", va="center",
            fontsize=11, fontweight="bold", color="white", zorder=6,
        )
    ax.set_aspect(1.5)  # 1° de longitude est plus court que 1° de latitude à 49° N
    ax.set_xlim(limites_x)
    ax.set_ylim(limites_y)
    ax.set_title(titre, fontsize=12)
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    style_graphique(fig, ax, SOURCE_CARTE)
    ax.title.set_fontsize(12)
    return fig


if not CHEMIN_CONTOURS.exists():
    st.info(
        f"Cartes indisponibles : fichier {CHEMIN_CONTOURS.name} introuvable dans data/external "
        "(voir la section « Reproduire l'analyse » du README)."
    )
else:
    contours = charger_contours()
    st.markdown(
        "**Comment lire les cartes** : chaque département est tracé avec son code. Sur la "
        "première carte, la couleur et le chiffre sont son prix médian du gazole (plus sombre "
        "= moins cher). Sur la seconde, chaque marqueur rouge est l'une des 5 communes les "
        "moins chères (au moins 5 stations, D-08) : sa lettre est la même que dans la liste à "
        "droite, et il est placé au plus près de la position moyenne de ses stations, parfois "
        "un peu décalé dans le centre de la région. Les communes les plus chères sont dans le "
        "tableau « Détails complets »."
    )
    legende_departements = " · ".join(
        f"**{code}** {nom}" for code, nom in NOMS_DEPARTEMENTS.items()
    )
    st.caption(f"Départements : {legende_departements}")

    # Carte 1 : le prix médian de chaque département (QA-1.1)
    st.markdown("**Où le gazole est-il le moins cher ? Prix médian par département**")
    prix_par_departement = dict(
        zip(par_departement["departement"].astype(str), par_departement["prix_median"])
    )
    if len(par_departement) > 1:
        titre_departements = (
            f"Le {moins_cher['departement']} est le moins cher "
            f"({fr(moins_cher['prix_median'], 3)} €/L), le {plus_cher['departement']} "
            f"le plus cher ({fr(plus_cher['prix_median'], 3)} €/L)"
        )
    else:
        titre_departements = (
            f"Prix médian du gazole dans le {moins_cher['departement']} : "
            f"{fr(moins_cher['prix_median'], 3)} €/L"
        )
    fig = tracer_carte_departements(prix_par_departement, titre_departements, contours)
    afficher_graphique(fig)

    # Carte 2 : les 5 communes les moins chères (QA-1.2)
    st.markdown("**Où sont les communes les moins chères ?**")
    # Position moyenne des stations de chaque commune classée (D-08)
    positions_communes = (
        stations_carte.groupby(["departement", "ville"])
        .agg(latitude=("latitude", "mean"), longitude=("longitude", "mean"))
        .reset_index()
    )
    communes_posees = communes.assign(departement=communes["departement"].astype(str)).merge(
        positions_communes, on=["departement", "ville"], how="inner", validate="one_to_one"
    )
    # Le classement est trié du moins cher au plus cher : la lettre a est la moins chère
    moins_cheres_carte = communes_posees.head(NB_COMMUNES)
    if moins_cheres_carte.empty:
        st.info("Pas assez de communes d'au moins 5 stations à placer avec ces filtres.")
    else:
        col_carte, col_liste = st.columns([2, 1])
        with col_carte:
            fig = tracer_carte_communes(
                moins_cheres_carte,
                f"Les {len(moins_cheres_carte)} communes les moins chères : "
                f"de {fr(moins_cheres_carte['prix_median'].min(), 3)} à "
                f"{fr(moins_cheres_carte['prix_median'].max(), 3)} €/L",
                contours, departements_choisis,
            )
            afficher_graphique(fig)
        with col_liste:
            st.markdown(f"**Les {len(moins_cheres_carte)} communes les moins chères**")
            for lettre, (_, commune) in zip(LETTRES_COMMUNES, moins_cheres_carte.iterrows()):
                st.markdown(
                    f"**{lettre}** · {commune['ville']} ({commune['departement']})  \n"
                    f"{fr(commune['prix_median'], 3)} €/L · {commune['nb_stations']} stations"
                )
    st.caption(
        f"{nb_sans_position} station(s) sur {len(prix_par_station)} sans coordonnées "
        "(stations absentes du flux actuel, ANO-13) : elles ne sont pas affichées et leurs "
        "communes peuvent manquer. Position d'une commune = moyenne des positions de ses "
        "stations. Contours des départements : IGN, Admin Express COG 2018 (tracés simplifiés, "
        "dépôt france-geojson de G. David), Licence Ouverte."
    )

st.caption(
    "H-2 (Paris plus cher que la grande couronne) : confirmée sur 2021-2023 sans filtre, "
    "75 le plus cher chaque année. À nuancer : le 92 n'est qu'à 0,5 à 2,3 cts/L de Paris "
    "selon l'année, et l'écart avec la grande couronne tombe à 3,4-4,2 cts/L en 2022 "
    "(12,6 à 14,9 cts/L en 2021 et en 2023)."
)

with st.expander("Détails complets des communes et départements"):
    col_t1, col_t2 = st.columns(2)

    with col_t1:
        st.caption("**Communes** · classement complet (au moins 5 stations, D-08)")
        st.dataframe(
            communes.rename(columns={
                "departement": "Dépt",
                "ville": "Commune",
                "prix_median": "Prix médian (€/L)",
                "nb_stations": "Stations",
                "ecart_med_reg_cts": "Écart région (cts/L)",
                "ecart_med_reg_eur_100l": "Écart région (€/100 L)",
            }),
            hide_index=True,
            width="stretch",
            row_height=HAUTEUR_LIGNE,
        )

    with col_t2:
        st.caption("**Départements** · prix, écarts et surcoût autoroute (D-19)")
        autoroute_dep = ecart_autoroute_par_departement(prix_filtre, SEUIL_STATIONS_A)
        tableau = par_departement[["departement", "prix_median", "ecart_cts", "nb_stations"]].copy()
        tableau["departement"] = tableau["departement"].astype(str)
        if not autoroute_dep.empty:
            autoroute_dep["departement"] = autoroute_dep["departement"].astype(str)
            # D-19 : l'écart n'est affiché que pour les départements d'au moins 5 stations A
            autoroute_dep["surcout_a"] = autoroute_dep["ecart_cts"].where(
                autoroute_dep["interprete"]
            )
            tableau = tableau.merge(
                autoroute_dep[["departement", "surcout_a", "nb_stations_a"]],
                on="departement",
                how="left",
            )
        # Mise en forme française ; « — » quand l'écart autoroute n'est pas interprétable (D-19)
        tableau["prix_median"] = tableau["prix_median"].map(lambda prix: fr(prix, 3))
        tableau["ecart_cts"] = tableau["ecart_cts"].map(fr)
        if "surcout_a" in tableau:
            tableau["surcout_a"] = tableau["surcout_a"].map(
                lambda ecart: fr(ecart, signe=True) if pd.notna(ecart) else "—"
            )
            tableau["nb_stations_a"] = tableau["nb_stations_a"].fillna(0).astype(int)
        st.dataframe(
            tableau.rename(columns={
                "departement": "Dépt",
                "prix_median": "€/L",
                "ecart_cts": "Écart (cts)",
                "nb_stations": "Stations",
                "surcout_a": "Autoroute (cts)",
                "nb_stations_a": "Stations A",
            }),
            hide_index=True,
            width="stretch",
            row_height=HAUTEUR_LIGNE,
        )

# --- Graphique autoroute (TB-03) ---
couleur = sns.color_palette("viridis", 3)[1]
if autoroute_ok:
    st.subheader(
        f"Autoroute : {fr(surcout_cts, signe=True)} cts/L de surcoût médian, "
        f"soit {euros(surcout_cts, volume)}"
    )
    par_trimestre = ecart_autoroute_par_periode(ecart_hebdo, "trimestre")
    par_trimestre["periode"] = (
        "T" + par_trimestre["trimestre"].astype(str)
        + " " + par_trimestre["annee"].astype(str).str[2:]
    )
    fig, ax = plt.subplots(figsize=TAILLE_BARRES)
    sns.barplot(data=par_trimestre, x="periode", y="ecart_cts", color=couleur, ax=ax)
    ax.axhline(0, color="grey", linewidth=0.8)
    nb_positifs = (par_trimestre["ecart_cts"] > 0).sum()
    ax.set_title(
        f"Autoroute : {fr(surcout_cts, signe=True)} cts/L de surcoût médian, "
        f"plus chère {nb_positifs} trimestre(s) sur {len(par_trimestre)}"
    )
    ax.set_xlabel(
        f"Trimestre (≥ {par_trimestre['nb_a_min'].min():.0f} stations d'autoroute "
        "chaque semaine)"
    )
    ax.set_ylabel("Surcoût autoroute (cts/L)")
    style_graphique(fig, ax, SOURCE_GRAPHIQUE)
    afficher_graphique(fig)
    st.caption(
        "H-1 (gazole plus cher sur autoroute) : confirmée sur 2021-2023 sans filtre, "
        "plus cher 153 semaines sur 157. L'écart baisse dès le T1 2022 (+8,8 cts/L), avant "
        "la remise du 01/04, puis tombe à +1,05 cts/L au T4 2022, avec 4 semaines "
        "négatives consécutives en octobre 2022 (QA-3.2) : les données n'en établissent "
        "pas la cause."
    )
else:
    st.subheader("Autoroute : écart non calculable avec ces filtres")
    st.info("Pas assez de stations d'autoroute dans la sélection pour tracer l'écart (D-19).")

# --- Choc : évolution hebdomadaire des prix (TB-04) ---
st.subheader("Choc : le prix médian autour des remises et des chocs de 2022")
# Dates et sources viennent de src/indicators.py : aucune date n'est écrite ici
chocs = evenements_chocs_2022()
# Les changements de remise de l'État y figurent comme des événements d'un jour :
# on les retire et on les remplace par de vraies périodes
chocs = chocs[~chocs["evenement"].str.startswith("[Remise État]")]

periodes_etat = []
for i in range(len(evenements) - 1):
    ligne = evenements.iloc[i]
    suivante = evenements.iloc[i + 1]
    # Une remise dure jusqu'au jour qui précède le changement suivant
    periodes_etat.append({
        "date_debut": ligne["date_effet"],
        "date_fin": suivante["date_effet"] - pd.Timedelta(days=1),
        "evenement": f"[Remise État] {ligne['remise_apres_cts']} cts/L TTC",
        "source": ligne["source"],
    })
periodes = pd.concat([chocs, pd.DataFrame(periodes_etat)], ignore_index=True)

# On ne garde que les périodes qui touchent la période filtrée
periodes = periodes[(periodes["date_fin"] >= debut) & (periodes["date_debut"] <= fin)]
periodes = periodes.sort_values(["date_debut", "date_fin", "evenement"]).reset_index(drop=True)
periodes["numero"] = periodes.index + 1
# La catégorie est le mot entre crochets au début du libellé
periodes["categorie"] = periodes["evenement"].str.split("]").str[0].str.strip("[")

# Ordre d'apparition : la frise se lit de haut en bas comme la chronologie
categories = list(periodes["categorie"].drop_duplicates())
# Palette qualitative pensée pour le daltonisme : les catégories se distinguent sans se ressembler
palette = dict(zip(categories, sns.color_palette("colorblind", len(categories))))
COULEUR_TEXTE = "#111111"
UN_JOUR = pd.Timedelta(days=1)

# Haut : la courbe. Bas : une frise, une ligne par catégorie, où se lisent les numéros
# dans l'ordre chronologique, hors de la zone de la courbe
nb_lignes = 1 if periodes.empty else 2
fig, axes = plt.subplots(
    nb_lignes, 1, figsize=(12, 4.5 if periodes.empty else 6.5), sharex=True, squeeze=False,
    gridspec_kw={"height_ratios": [3, 1.3][:nb_lignes]},
)
ax = axes[0][0]
sns.lineplot(data=mediane, x="semaine", y="prix_median", color=couleur, ax=ax)

for _, periode in periodes.iterrows():
    teinte = palette[periode["categorie"]]
    # Sur la courbe : bande ou trait pâle seulement, sans numéro, pour relier la frise au prix
    if periode["date_debut"] == periode["date_fin"]:
        ax.axvline(periode["date_debut"], color=teinte, linewidth=1.5, alpha=0.8)
    else:
        ax.axvspan(periode["date_debut"], periode["date_fin"] + UN_JOUR, color=teinte, alpha=0.18)
# Les bandes ne doivent pas élargir l'axe au-delà de la période filtrée
ax.set_xlim(mediane["semaine"].min(), mediane["semaine"].max())
ax.set_title(
    f"De {fr(mediane['prix_median'].iloc[0], 2)} à "
    f"{fr(mediane['prix_median'].iloc[-1], 2)} €/L, pic à {fr(pic['prix_median'], 2)} €/L "
    f"le {pic['semaine']:%d/%m/%y}"
)
ax.set_ylabel("Prix médian (€/L)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
bas_axe = ax

if not periodes.empty:
    ax_frise = axes[1][0]
    ligne_de = {categorie: rang for rang, categorie in enumerate(categories)}
    cadre_numero = {
        "boxstyle": "round,pad=0.15", "facecolor": "white",
        "edgecolor": COULEUR_TEXTE, "linewidth": 0.8,
    }
    for _, periode in periodes.iterrows():
        ligne = ligne_de[periode["categorie"]]
        teinte = palette[periode["categorie"]]
        if periode["date_debut"] == periode["date_fin"]:
            ax_frise.plot(periode["date_debut"], ligne, marker="D", markersize=10, color=teinte)
            # Pas de place dans un losange : le numéro se lit juste à côté
            position, alignement = periode["date_debut"] + 6 * UN_JOUR, "left"
        else:
            ax_frise.hlines(
                ligne, periode["date_debut"], periode["date_fin"] + UN_JOUR,
                color=teinte, linewidth=24,
            )
            position = periode["date_debut"] + (periode["date_fin"] - periode["date_debut"]) / 2
            alignement = "center"
        ax_frise.text(
            position, ligne, str(periode["numero"]), ha=alignement, va="center",
            fontsize=11, fontweight="bold", color=COULEUR_TEXTE, bbox=cadre_numero,
        )
    ax_frise.set_yticks(range(len(categories)))
    ax_frise.set_yticklabels(categories)
    # Bornes inversées : la première catégorie apparue est tout en haut
    ax_frise.set_ylim(len(categories) - 0.3, -0.7)
    ax_frise.set_ylabel("Événements")
    ax_frise.tick_params(colors=COULEUR_TEXTE, labelsize=11)
    ax_frise.yaxis.label.set_color(COULEUR_TEXTE)
    ax_frise.yaxis.label.set_fontsize(12)
    for bord in ax_frise.spines.values():
        bord.set_color(COULEUR_TEXTE)
    bas_axe = ax_frise

bas_axe.set_xlabel("Semaine · numéros : liste des événements sous le graphique")
style_graphique(fig, bas_axe, SOURCE_GRAPHIQUE)
# style_graphique met en forme l'axe qu'on lui donne : on applique la même règle à la courbe
ax.title.set_color(COULEUR_TEXTE)
ax.title.set_fontsize(14)
ax.yaxis.label.set_color(COULEUR_TEXTE)
ax.yaxis.label.set_fontsize(12)
ax.tick_params(colors=COULEUR_TEXTE, labelsize=11)
for bord in ax.spines.values():
    bord.set_color(COULEUR_TEXTE)
afficher_graphique(fig)
st.caption(
    "La frise situe les événements dans le temps : elle n'explique pas les variations du "
    "prix. Sur 2021-2023 sans filtre, les fortes hausses de mars, juin et octobre 2022 ne "
    "coïncident avec aucun événement de la liste sourcée (QA-4.2)."
)

# Libellé et source cliquable de chaque période
for _, periode in periodes.iterrows():
    if periode["date_debut"] == periode["date_fin"]:
        dates = f"{periode['date_debut']:%d/%m/%Y}"
    else:
        dates = f"{periode['date_debut']:%d/%m/%Y} → {periode['date_fin']:%d/%m/%Y}"
    st.markdown(
        f"{periode['numero']}. {dates} · {periode['evenement']} · [source]({periode['source']})"
    )

st.caption(
    "H-3 (les prix de 2022 intègrent la remise) : nuancée sur 2021-2023 sans filtre, "
    "4 changements de montant sur 4 de même sens, 3 sur 4 d'ampleur comparable à la remise "
    "(seuil fixé après examen des résultats ; ces 3 variations valent 1,5 à 1,7 fois la "
    "remise). Ce sont des coïncidences datées, pas des causes (EF-08)."
)

# --- Pied de page : limites visibles (TB-05), source (CDC §13), export (TB-08) ---
col_p1, col_p2, col_p3 = st.columns([6, 1, 1], vertical_alignment="center")
col_p1.markdown(
    "⚠️ **Limites** : stations fermées sans ville (ANO-13) ; prix 2021 remis à l'échelle "
    "(ANO-06) ; première semaine de 2021 (3 jours) écartée de la courbe ; remise à la pompe "
    "en 2022 ; seulement trois années, dont 2022 est très particulière ; communes classées sur 5 à 7 stations ; une coïncidence avec un "
    "événement ne prouve pas un lien de cause. Voir « Détails »."
)
with col_p2.popover("Détails", width="stretch"):
    st.markdown(
        "- **Stations fermées (ANO-13)** : l'historique contient des stations absentes "
        "du flux actuel, donc sans description complète (ville notamment).\n"
        "- **Échelle des prix 2021 (ANO-06)** : remise à l'échelle avant calcul.\n"
        "- **Remise à la pompe 2022** : les changements de montant sont listés sous "
        "la courbe, avec leur source. Les autres variations ne sont que des "
        "coïncidences datées.\n"
        "- **Stations N** exclues du calcul autoroute (ANO-14).\n"
        "- **Pas de colonne d'enseigne** : les remises de TotalEnergies se lisent dans la "
        "médiane comme un facteur de confusion (EF-08), pas comme un effet mesuré ; cela "
        "touche l'écart autoroute du T3 2022.\n"
        "- **Effectifs** : Paris compte environ 50 stations et l'autoroute 26 à 39 par "
        "semaine ; les classements de communes reposent souvent sur 5 à 7 stations.\n"
        "- **Trois années seulement**, dont 2022 marquée par la remise : pas de "
        "saisonnalité démontrée.\n"
        "- **Grille hebdomadaire (ANO-17)** : une semaine à cheval sur deux années est "
        "rattachée à l'année de son dimanche.\n\n"
        f"{SOURCE}."
    )
col_p3.download_button(
    "Export CSV",
    data=prix_filtre.to_csv(index=False).encode("utf-8"),
    file_name="prix_gazole_idf_filtre.csv",
    mime="text/csv",
    width="stretch",
)

# --- Conclusion : la réponse au commanditaire, après les graphiques qui la justifient ---
st.info("**À retenir**\n\n" + "\n".join(lignes_synthese))
