import pandas as pd

from src.indicators import evenements_chocs_2022, variations_hebdo_extremes


def test_evenements_chocs_2022_periodes_et_dates_cles():
    df = evenements_chocs_2022()

    assert not df.empty
    assert (df["date_debut"] <= df["date_fin"]).all()

    remises_total = df[df["evenement"].str.contains("[Remise TotalEnergies]", regex=False)]
    assert len(remises_total) >= 1

    ete = remises_total[
        (remises_total["date_debut"] == pd.Timestamp("2022-07-01"))
        & (remises_total["date_fin"] == pd.Timestamp("2022-08-31"))
    ]
    assert len(ete) == 1

    greves = df[df["evenement"].str.contains("raffineries", case=False)]
    assert len(greves) == 1
    assert greves["date_debut"].iloc[0] < pd.Timestamp("2022-10-01")
    assert greves["date_debut"].iloc[0].month == 9


def test_evenements_chocs_2022_sources_renseignees():
    df = evenements_chocs_2022()

    assert df["source"].notna().all()
    assert (df["source"].str.strip() != "").all()
    for url in df["source"]:
        assert url.startswith("https://")
        assert url.rstrip("/") not in {
            "https://www.info.gouv.fr",
            "https://www.diplomatie.gouv.fr",
        }


def test_variations_hebdo_extremes_associe_evenement_chocs_2022():
    mediane = pd.DataFrame({
        "semaine": pd.to_datetime([
            "2022-06-26",
            "2022-07-03",
            "2022-07-10",
            "2022-07-17",
        ]),
        "prix_median": [2.05, 1.92, 1.91, 1.93],
        "nb_stations": [100, 100, 100, 100],
    })

    res = variations_hebdo_extremes(mediane, nb_extremes=1)
    baisse_ete = res[res["type"] == "baisse"].iloc[0]

    assert "[Remise TotalEnergies]" in baisse_ete["evenement_coincident"]


def test_variations_hebdo_extremes_sans_evenement():
    evenements_vides = pd.DataFrame(columns=["evenement", "date_debut", "date_fin"])
    mediane = pd.DataFrame({
        "semaine": pd.to_datetime([
            "2021-01-10",
            "2021-01-17",
            "2021-01-24",
        ]),
        "prix_median": [1.30, 1.35, 1.28],
        "nb_stations": [100, 100, 100],
    })

    res = variations_hebdo_extremes(mediane, evenements=evenements_vides, nb_extremes=1)
    assert (res["evenement_coincident"] == "").all()


def test_variations_hebdo_extremes_greves_octobre_2022():
    mediane = pd.DataFrame({
        "semaine": pd.to_datetime([
            "2022-09-25",
            "2022-10-02",
            "2022-10-09",
        ]),
        "prix_median": [1.75, 1.92, 1.88],
        "nb_stations": [100, 100, 100],
    })

    res = variations_hebdo_extremes(mediane, nb_extremes=1)
    hausse_greves = res[res["type"] == "hausse"].iloc[0]

    assert "raffineries" in hausse_greves["evenement_coincident"].lower()


def test_variations_hebdo_extremes_choc_24_fevrier_2022():
    mediane = pd.DataFrame({
        "semaine": pd.to_datetime([
            "2022-02-20",
            "2022-02-27",
            "2022-03-06",
        ]),
        "prix_median": [1.65, 1.78, 1.85],
        "nb_stations": [100, 100, 100],
    })

    res = variations_hebdo_extremes(mediane, nb_extremes=1)
    hausse_choc = res[res["type"] == "hausse"].iloc[0]

    assert "[Choc marché]" in hausse_choc["evenement_coincident"]


def test_variations_hebdo_extremes_evenement_commencant_avant_fenetre():
    # L'événement TotalEnergies (01/07 -> 31/08) a déjà commencé avant la fenêtre
    # de 14 jours de la semaine du 2022-07-24 (fenêtre : 2022-07-11 au 2022-07-24)
    mediane = pd.DataFrame({
        "semaine": pd.to_datetime([
            "2022-07-10",
            "2022-07-17",
            "2022-07-24",
        ]),
        "prix_median": [1.95, 1.94, 1.82],
        "nb_stations": [100, 100, 100],
    })

    res = variations_hebdo_extremes(mediane, nb_extremes=1)
    baisse = res[res["type"] == "baisse"].iloc[0]

    assert "[Remise TotalEnergies]" in baisse["evenement_coincident"]