import io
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
    ecart_autoroute_hebdo,
    ecart_autoroute_par_departement,
    ecart_autoroute_par_periode,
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
NB_COMMUNES = 5  # taille du classement des communes (QA-1.2)
HAUTEUR_LIGNE = 28  # lignes de tableau plus serrées que les 35 px par défaut
# §13 du CDC : producteur et date de dernière mise à jour visibles dans le tableau de bord
SOURCE = (
    "Source : ministère de l'Économie, prix des carburants (historique annuel mis à jour "
    f"le 18/04/2024), Licence Ouverte Etalab 2.0, téléchargé le {DATE_TELECHARGEMENT}"
)
# Pleine largeur de page : à 12 pouces, les tailles de texte (en pt) restent réelles à l'écran
TAILLE_COURBE = (12, 5)
TAILLE_BARRES = (12, 4.5)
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
def classement_communes(debut, fin, departements):
    return prix_median_par_commune(filtrer_historique(debut, fin, departements))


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
evenements = evenements_remise_2022()
extremes = variations_hebdo_extremes(mediane, evenements, nb_extremes=1)

# --- En-tête et synthèse ---
st.title("Prix du gazole en Île-de-France")
if len(par_departement) > 1 and autoroute_ok:
    synthese = (
        f"Le lieu pèse plus que le moment : {fr(plus_cher['ecart_cts'])} cts/L entre "
        f"départements, {fr(surcout_cts, signe=True)} cts/L sur autoroute, "
        "aucun mois ni jour fiable sur 2021-2023."
    )
else:
    synthese = "Aucun mois ni jour de la semaine ne se détache de façon fiable sur 2021-2023."
st.info(f"**À retenir :** {synthese}")
st.sidebar.caption(
    "Filtre par semaines entières, datées du dimanche : "
    f"du {prix_filtre['semaine'].min():%d/%m/%Y} au {prix_filtre['semaine'].max():%d/%m/%Y} · "
    f"{len(departements_choisis)} département(s) · "
    f"{prix_filtre['id_station'].nunique()} stations"
)

# --- Bandeau de KPI : une carte par question (TB-01) ---
col_ou, col_auto, col_quand, col_evol = st.columns(4)

if len(par_departement) > 1:
    carte_kpi(
        col_ou,
        "OÙ · départements extrêmes",
        f"{moins_cher['departement']}",
        [
            (
                f"Moins cher · {fr(moins_cher['prix_median'], 3)} €/L · "
                f"{moins_cher['nb_stations']} stations"
            ),
            (
                f"Plus cher · {plus_cher['departement']} · "
                f"{fr(plus_cher['prix_median'], 3)} €/L · {plus_cher['nb_stations']} stations"
            ),
            (
                f"Écart : {fr(plus_cher['ecart_cts'])} cts/L · "
                f"{euros(plus_cher['ecart_cts'], volume)}"
            ),
        ],
    )
else:
    carte_kpi(
        col_ou,
        "OÙ · prix médian du département",
        f"{fr(moins_cher['prix_median'], 3)} €/L",
        [f"{moins_cher['nb_stations']} stations", "Choisir plusieurs départements pour comparer"],
    )

if autoroute_ok:
    carte_kpi(
        col_auto,
        "AUTOROUTE · surcoût médian",
        f"{fr(surcout_cts, signe=True)} cts/L",
        [
            f"soit {euros(surcout_cts, volume)} de " + ("surcoût" if surcout_cts > 0 else "moins"),
            # Q-05 : nombre de stations de chaque groupe, semaine par semaine
            (
                f"{ecart_hebdo['nb_a'].min():.0f}–{ecart_hebdo['nb_a'].max():.0f} stations A, "
                f"{ecart_hebdo['nb_r'].min():.0f}–{ecart_hebdo['nb_r'].max():.0f} R / sem."
            ),
            (
                f"positif {(ecart_hebdo['ecart_cts'] > 0).sum()} semaine(s) "
                f"sur {ecart_hebdo['ecart_cts'].notna().sum()}"
            ),
        ],
    )
else:
    carte_kpi(
        col_auto,
        "AUTOROUTE · surcoût médian",
        "—",
        [f"{nb_stations_a} station(s) A : il en faut {SEUIL_STATIONS_A} (D-19)"],
    )

carte_kpi(
    col_quand,
    "QUAND · constat 2021-2023",
    "Aucun fiable",
    [
        "Mois : établi hors filtres (H-4)",
        "Jours : ±0,3 ct/L (QA-2.3)",
    ],
)

if extremes.empty:
    carte_kpi(col_evol, "ÉVOLUTION · variations extrêmes", "—", ["Il faut au moins deux semaines."])
else:
    hausse = extremes[extremes["type"] == "hausse"].iloc[0]
    baisse = extremes[extremes["type"] == "baisse"].iloc[0]
    # Sur une période courte, la « plus forte hausse » peut être une baisse (ou
    # l'inverse) : on n'affiche que les vraies hausses (> 0) et les vraies baisses (< 0)
    if hausse["variation_cts"] > 0:
        texte_hausse = fr(hausse["variation_cts"], signe=True)
        date_hausse = f"{hausse['semaine']:%d/%m/%y}"
    else:
        texte_hausse, date_hausse = "—", "aucune hausse"
    if baisse["variation_cts"] < 0:
        texte_baisse = fr(baisse["variation_cts"], signe=True)
        date_baisse = f"{baisse['semaine']:%d/%m/%y}"
        evenement_baisse = baisse["evenement_coincident"] or ""
    else:
        texte_baisse, date_baisse, evenement_baisse = "—", "aucune baisse", ""
    carte_kpi(
        col_evol,
        "ÉVOLUTION · hausse / baisse max",
        f"{texte_hausse} / {texte_baisse}",
        [
            # Les semaines sont datées du dimanche qui les termine
            f"cts/L · sem. au {date_hausse} / {date_baisse}",
            evenement_baisse,
        ],
    )

# --- Quand : le constat sur les mois et les jours (H-4, QA-2.3) ---
st.subheader("Quand : aucun mois ni jour de la semaine ne se détache de façon fiable")
st.markdown(
    "- **Mois** : constat établi sur l'ensemble 2021-2023, hors filtres (H-4).\n"
    "- **Jours de la semaine** : écart de ±0,3 ct/L seulement (QA-2.3)."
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
    st.info("Choisis plusieurs départements pour comparer.")

st.markdown(
    f"Communes avec au moins 5 stations (D-08) · "
    f"{len(communes)} commune(s) classée(s)"
)

if communes.empty:
    st.info("Aucune commune ne compte au moins 5 stations pour les filtres sélectionnés.")
else:
    col_moins_chere, col_plus_chere = st.columns(2)
    with col_moins_chere.container(border=True):
        st.markdown("**Communes les moins chères**")
        for rang, commune in moins_cheres.iterrows():
            st.markdown(
                f"{rang + 1}. **{commune['ville']}** — "
                f"{fr(commune['prix_median'], 3)} €/L · {commune['nb_stations']} stations"
            )
    with col_plus_chere.container(border=True):
        st.markdown("**Communes les plus chères**")
        for rang, commune in plus_cheres.iterrows():
            st.markdown(
                f"{rang + 1}. **{commune['ville']}** — "
                f"{fr(commune['prix_median'], 3)} €/L · {commune['nb_stations']} stations"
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
    st.info("Pas assez de stations d'autoroute dans la sélection pour tracer l'écart (D-19).")

# --- Choc : évolution hebdomadaire des prix (TB-04) ---
fig, ax = plt.subplots(figsize=TAILLE_COURBE)
sns.lineplot(data=mediane, x="semaine", y="prix_median", color=couleur, ax=ax)
for date_effet in evenements["date_effet"]:
    if debut <= date_effet <= fin:
        ax.axvline(date_effet, color="grey", linestyle="--", linewidth=0.8)
pic = mediane.loc[mediane["prix_median"].idxmax()]
# TB-04 : le titre énonce le constat, recalculé selon les filtres
ax.set_title(
    f"De {fr(mediane['prix_median'].iloc[0], 2)} à "
    f"{fr(mediane['prix_median'].iloc[-1], 2)} €/L, pic à {fr(pic['prix_median'], 2)} €/L "
    f"le {pic['semaine']:%d/%m/%y}"
)
ax.set_xlabel("Semaine · tirets : changements de la remise, inclus dans les prix (H-3)")
ax.set_ylabel("Prix médian (€/L)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%y"))
style_graphique(fig, ax, SOURCE_GRAPHIQUE)
afficher_graphique(fig)

# --- Pied de page : limites visibles (TB-05), source (CDC §13), export (TB-08) ---
col_p1, col_p2, col_p3 = st.columns([6, 1, 1], vertical_alignment="center")
col_p1.caption(
    "⚠️ **Limites** : stations fermées sans ville (ANO-13) ; prix 2021 remis à l'échelle "
    "(ANO-06) ; remise à la pompe en 2022 ; stations N exclues de l'écart autoroute (ANO-14) ; "
    "une coïncidence avec un événement ne prouve pas un lien de cause."
)
with col_p2.popover("Détails", width="stretch"):
    st.markdown(
        "- **Stations fermées (ANO-13)** : l'historique contient des stations absentes "
        "du flux actuel, donc sans description complète (ville notamment).\n"
        "- **Échelle des prix 2021 (ANO-06)** : remise à l'échelle avant calcul.\n"
        "- **Remise à la pompe 2022** : changements le 01/04, le 01/09 et le 16/11/2022, "
        "fin le 01/01/2023 (info.gouv.fr). Les autres variations ne sont que des "
        "coïncidences datées.\n"
        "- **Stations N** exclues du calcul autoroute (ANO-14).\n\n"
        f"{SOURCE}."
    )
col_p3.download_button(
    "Export CSV",
    data=prix_filtre.to_csv(index=False).encode("utf-8"),
    file_name="prix_gazole_idf_filtre.csv",
    mime="text/csv",
    width="stretch",
)
