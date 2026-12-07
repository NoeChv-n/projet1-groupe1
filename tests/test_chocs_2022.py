import pandas as pd

from src.indicators import evenements_chocs_2022, variations_hebdo_extremes


def test_evenements_chocs_2022_periodes_et_dates_cles():
    df = evenements_chocs_2022()

    assert not df.empty
    assert (df["date_debut"] <= df["date_fin"]).all()

    ete = df[df["evenement"].str.contains("été 2022", case=False)]
    assert len(ete) == 1
    assert ete["date_debut"].iloc[0] == pd.Timestamp("2022-07-01")
    assert ete["date_fin"].iloc[0] == pd.Timestamp("2022-08-31")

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

    assert "été 2022" in baisse_ete["evenement_coincident"]