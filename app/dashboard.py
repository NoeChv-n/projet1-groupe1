import io
import json
import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.path as chemin_mpl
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

# Contours des départements (source en attente d'accord du commanditaire, CDC §3)
CHEMIN_CONTOURS = RACINE / "data" / "external" / "departements_idf.geojson"
CHEMIN_PARQUET = RACINE / "data" / "processed" / "historique_joint_idf.parquet"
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
    f"Licence Etalab 2.0, téléchargé le {DATE_TELECHARGEMENT}"
)
TAILLE_CARTE = (7, 5.4)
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
def classement_communes(debut, fin, departements):
    return prix_median_par_commune(filtrer_historique(debut, fin, departements))


@st.cache_data
def ecarts_mensuels_filtres(debut, fin, departements):
    # Réutilise filtrer_historique (déjà en cache) : pas de seconde lecture du Parquet
    return ecart_mensuel_a_l_annee(filtrer_historique(debut, fin, departements))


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
if len(par_departement) > 1 and autoroute_ok:
    synthese = (
        f"{phrase_quand} ; "
        f"{fr(plus_cher['ecart_cts'])} cts/L entre départements ; "
        f"{fr(surcout_cts, signe=True)} cts/L sur autoroute ; "
        f"prix médian au plus haut à {fr(pic['prix_median'], 2)} €/L le {pic['semaine']:%d/%m/%y}."
    )
else:
    synthese = f"{phrase_quand[0].upper()}{phrase_quand[1:]}."
st.info(f"**À retenir :** {synthese}")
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
    # Titre court : « À retenir » donne déjà la phrase complète juste au-dessus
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
    ax.set_title(
        f"Les écarts mensuels vont de {fr(plus_bas['ecart_cts'], signe=True)} à "
        f"{fr(plus_haut['ecart_cts'], signe=True)} cts/L : ils suivent la hausse de chaque année"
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
        "L'hypothèse H-4 (juillet et août) est dans le tableau des hypothèses plus bas."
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

# --- Où : position des stations (pas de fond de carte : ce serait une nouvelle source, §3) ---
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


def cadrer_carte(lot):
    """Limites (x, y) en degrés : les 5 communes, une marge et une taille minimale."""
    marge = 0.15
    largeur = max(lot["longitude"].max() - lot["longitude"].min() + 2 * marge, 0.9)
    hauteur = max(lot["latitude"].max() - lot["latitude"].min() + 2 * marge, 0.6)
    centre_x = (lot["longitude"].max() + lot["longitude"].min()) / 2
    centre_y = (lot["latitude"].max() + lot["latitude"].min()) / 2
    return (
        (centre_x - largeur / 2, centre_x + largeur / 2),
        (centre_y - hauteur / 2, centre_y + hauteur / 2),
    )


def position_code(polygone, limites_x, limites_y, lot):
    """Où écrire le code d'un département : au centre de sa partie visible, loin des communes."""
    contour = chemin_mpl.Path(polygone)
    # Grille de 30 x 30 points dans le cadre : on garde ceux qui tombent dans le département
    grille = [
        (limites_x[0] + (limites_x[1] - limites_x[0]) * (i + 0.5) / 30,
         limites_y[0] + (limites_y[1] - limites_y[0]) * (j + 0.5) / 30)
        for i in range(30) for j in range(30)
    ]
    dedans = [point for point, ok in zip(grille, contour.contains_points(grille)) if ok]
    if len(dedans) < 4:  # département absent du cadre
        return None
    centre = (
        sum(point[0] for point in dedans) / len(dedans),
        sum(point[1] for point in dedans) / len(dedans),
    )

    def distance_commune_proche(point):
        # Distance en degrés, longitude comptée 1,5 fois moins : 1° de longitude est plus court
        return min(
            ((point[0] - x) / 1.5) ** 2 + (point[1] - y) ** 2
            for x, y in zip(lot["longitude"], lot["latitude"])
        ) ** 0.5

    def distance_au_centre(point):
        return (point[0] - centre[0]) ** 2 + (point[1] - centre[1]) ** 2

    libres = [point for point in dedans if distance_commune_proche(point) > 0.06]
    if not libres:
        return centre
    return min(libres, key=distance_au_centre)


def tracer_carte_communes(lot, titre, forme, contours, prix_departement, echelle):
    """Carte de toute l'Île-de-France (couleur = prix médian du département) et 5 communes."""
    fig, ax = plt.subplots(figsize=TAILLE_CARTE)
    limites_x, limites_y = cadrer_carte(lot)
    for contour in contours:
        code = contour["properties"]["code"]
        geometrie = contour["geometry"]
        polygones = geometrie["coordinates"] if geometrie["type"] == "MultiPolygon" else [
            geometrie["coordinates"]
        ]
        for polygone in polygones:
            xs = [point[0] for point in polygone[0]]
            ys = [point[1] for point in polygone[0]]
            if code in prix_departement:
                ax.fill(xs, ys, color=echelle.to_rgba(prix_departement[code]), alpha=0.6)
            else:
                ax.fill(xs, ys, color="#dddddd")  # département hors filtre : gris
            ax.plot(xs, ys, color="#111111", linewidth=0.8)
            position = position_code(polygone[0], limites_x, limites_y, lot)
            if position is not None:
                # Le code est écrit en gras : la légende au-dessus des cartes donne le nom
                ax.text(
                    position[0], position[1], code, ha="center", va="center",
                    fontsize=14, fontweight="bold", color="#111111", zorder=2,
                    bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "alpha": 0.85,
                          "edgecolor": "none"},
                )
    # Marqueurs orange (couleur sûre pour le daltonisme) : le numéro est le rang de la commune
    ax.scatter(
        lot["longitude"], lot["latitude"], marker=forme, s=420, color="#E69F00",
        edgecolor="#111111", linewidth=1.5, zorder=3,
    )
    for rang, (_, commune) in enumerate(lot.iterrows(), start=1):
        decalage_y = -2 if forme == "^" else 0  # le centre visuel d'un triangle est plus bas
        ax.annotate(
            str(rang), (commune["longitude"], commune["latitude"]), ha="center", va="center",
            xytext=(0, decalage_y), textcoords="offset points",
            fontsize=12, fontweight="bold", color="#111111", zorder=4,
        )
    fig.colorbar(echelle, ax=ax, label="Prix médian du département (€/L)", fraction=0.04, pad=0.02)
    ax.set_aspect(1.5)  # 1° de longitude est plus court que 1° de latitude à 49° N
    ax.set_xlim(limites_x)
    ax.set_ylim(limites_y)
    ax.set_title(titre, fontsize=12)
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    style_graphique(fig, ax, SOURCE_CARTE)
    ax.title.set_fontsize(12)
    return fig


st.markdown("**Où sont les communes les plus chères et les moins chères ?**")
if not CHEMIN_CONTOURS.exists():
    st.info(
        "Cartes indisponibles : le fichier des contours des départements est absent "
        "(nouvelle source, en attente de l'accord du commanditaire, CDC §3)."
    )
elif stations_carte.empty or communes.empty:
    st.info("Pas assez de données pour tracer les cartes avec ces filtres.")
else:
    with open(CHEMIN_CONTOURS, encoding="utf-8") as fichier:
        contours = json.load(fichier)["features"]
    prix_departement = dict(
        zip(par_departement["departement"].astype(str), par_departement["prix_median"])
    )
    noms_departements = {
        contour["properties"]["code"]: contour["properties"]["nom"] for contour in contours
    }
    # Position moyenne des stations de chaque commune classée (D-08)
    positions_communes = (
        stations_carte.groupby(["departement", "ville"])
        .agg(latitude=("latitude", "mean"), longitude=("longitude", "mean"))
        .reset_index()
    )
    communes_placees = communes.assign(departement=communes["departement"].astype(str)).merge(
        positions_communes, on=["departement", "ville"], how="inner", validate="one_to_one"
    )
    # Moins de 10 communes : on réduit les deux classements pour qu'ils ne se recouvrent pas
    nb_par_carte = min(NB_COMMUNES, len(communes_placees) // 2)
    moins_cheres_carte = communes_placees.head(nb_par_carte)
    # La plus chère d'abord : le numéro 1 est la commune la plus chère
    plus_cheres_carte = communes_placees.tail(nb_par_carte).iloc[::-1]

    # Même échelle de couleurs sur les deux cartes pour qu'elles soient comparables
    bornes = (min(prix_departement.values()), max(prix_departement.values()))
    echelle = plt.cm.ScalarMappable(norm=plt.Normalize(*bornes), cmap="viridis")

    st.markdown(
        "**Comment lire les cartes** : les nombres en gras sur fond blanc (75, 77…) sont les "
        "numéros des départements, la couleur du fond est leur prix médian. "
        "Les marqueurs orange numérotés de 1 à 5 sont les communes, dans l'ordre de la liste "
        "à droite de chaque carte."
    )
    legende_departements = " · ".join(
        f"**{code}** {nom}" for code, nom in sorted(noms_departements.items())
    )
    st.caption(f"Départements : {legende_departements}")

    if nb_par_carte == 0:
        st.info("Pas assez de communes d'au moins 5 stations à placer pour deux classements.")
    for lot, forme, adjectif in (
        (plus_cheres_carte, "^", "plus chères"),
        (moins_cheres_carte, "o", "moins chères"),
    ):
        if lot.empty:
            continue
        col_carte, col_liste = st.columns([2, 1])
        with col_carte:
            fig = tracer_carte_communes(
                lot,
                f"Les {len(lot)} communes les {adjectif} : "
                f"de {fr(lot['prix_median'].min(), 3)} à {fr(lot['prix_median'].max(), 3)} €/L",
                forme, contours, prix_departement, echelle,
            )
            afficher_graphique(fig)
        with col_liste:
            symbole = "▲" if forme == "^" else "●"
            st.markdown(f"**{symbole} Les {len(lot)} communes les {adjectif}**")
            for rang, (_, commune) in enumerate(lot.iterrows(), start=1):
                st.markdown(
                    f"**{rang}** · {commune['ville']} ({commune['departement']})  \n"
                    f"{fr(commune['prix_median'], 3)} €/L · {commune['nb_stations']} stations"
                )
    st.caption(
        f"{nb_sans_position} station(s) sur {len(prix_par_station)} sans coordonnées "
        "(stations absentes du flux actuel, ANO-13) : leurs communes peuvent manquer. "
        "Position d'une commune = moyenne des positions de ses stations ; "
        "contours des départements : IGN, Admin Express COG 2018 (Licence Ouverte), simplifiés "
        "par gregoiredavid/france-geojson ; source en attente d'accord du commanditaire."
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
    ax.set_ylabel("Écart A − R (cts/L)")
    style_graphique(fig, ax, SOURCE_GRAPHIQUE)
    afficher_graphique(fig)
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

# Libellé et source cliquable de chaque période
for _, periode in periodes.iterrows():
    if periode["date_debut"] == periode["date_fin"]:
        dates = f"{periode['date_debut']:%d/%m/%Y}"
    else:
        dates = f"{periode['date_debut']:%d/%m/%Y} → {periode['date_fin']:%d/%m/%Y}"
    st.markdown(
        f"{periode['numero']}. {dates} · {periode['evenement']} · [source]({periode['source']})"
    )

# --- Hypothèses testées (EF-05) : résultats de 03_analyse, 2021-2023 hors filtres ---
st.subheader("Hypothèses : H-1 et H-2 confirmées, H-3 nuancée, H-4 infirmée")
hypotheses = pd.DataFrame({
    "Hypothèse": [
        "H-1 · Le gazole est plus cher sur autoroute",
        "H-2 · Paris est plus cher que la grande couronne",
        "H-3 · Les prix de 2022 intègrent la remise",
        "H-4 · Le gazole est plus cher en juillet et en août",
    ],
    "Résultat": ["Confirmée", "Confirmée", "Nuancée", "Infirmée"],
    "Chiffre clé": [
        "+8,8 cts/L en médiane, plus cher 153 semaines sur 157",
        (
            "75 le plus cher chaque année ; écart avec la grande couronne de 12,6 à 14,9 cts/L "
            "en 2021 et 2023, mais de 3,4 à 4,2 cts/L en 2022"
        ),
        "4 changements sur 4 de même sens, 3 sur 4 d'ampleur comparable à la remise",
        "juillet au-dessus de la médiane de l'année 1 fois sur 3, août 2 fois sur 3",
    ],
})
st.dataframe(hypotheses, hide_index=True, width="stretch")
st.caption(
    "Résultats de l'analyse (notebook 03_analyse) sur 2021-2023, indépendants des filtres. "
    "Ils décrivent des coïncidences, pas des causes (EF-08)."
)

# --- Pied de page : limites visibles (TB-05), source (CDC §13), export (TB-08) ---
col_p1, col_p2, col_p3 = st.columns([6, 1, 1], vertical_alignment="center")
col_p1.markdown(
    "⚠️ **Limites** : stations fermées sans ville (ANO-13) ; prix 2021 remis à l'échelle "
    "(ANO-06) ; remise à la pompe en 2022 ; seulement trois années, dont 2022 est très "
    "particulière ; communes classées sur 5 à 7 stations ; une coïncidence avec un "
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
