import pandas as pd
import pytest

from src.collecte_dvf import filtrer_ventes
from src.nettoyage_dpe import dpe_valides_a, normaliser_dpe
from src.rapprochement import bilan_selection, l93_vers_wgs84, rapprocher


@pytest.fixture
def resultat(dvf, dpe):
    ventes = filtrer_ventes(dvf)
    d = dpe_valides_a(normaliser_dpe(dpe, {}))
    app, compte = rapprocher(ventes, d)
    return ventes, app.set_index("id_mutation"), compte


def test_adresse_avec_indice(resultat):
    _, app, _ = resultat
    assert app.loc["2023-0001", "methode"] == "adresse"
    assert app.loc["2023-0001", "etiquette"] == "E"      # pas l'ancien G remplacé
    assert app.loc["2024-0003", "methode"] == "adresse"


def test_proximite(resultat):
    _, app, _ = resultat
    assert app.loc["2023-0006", "methode"] == "proximite"
    assert "2023-0007" not in app.index                   # 60 m


def test_fenetre_de_dates(resultat):
    _, app, _ = resultat
    assert "2024-0008" not in app.index                   # 800 jours avant
    assert app.loc["2024-0009", "etiquette"] == "A"       # 20 jours après


def test_ambigus_et_compteurs(resultat):
    ventes, app, c = resultat
    assert "2022-0051" not in app.index and "2022-0052" not in app.index
    assert c == {"ventes": 9, "adresse": 3, "proximite": 1, "ambigues": 2,
                 "sans_dpe": 3}
    assert c["adresse"] + c["proximite"] + c["ambigues"] + c["sans_dpe"] == len(ventes)


def test_dpe_jamais_reutilise(resultat):
    _, app, _ = resultat
    assert app.numero_dpe.is_unique


def test_maison_deux_dpe_prend_le_plus_recent(dvf, dpe):
    extra = dpe[dpe.numero_dpe == "DPE0003"].assign(
        numero_dpe="DPE0003bis", date_dpe="2023-02-01", etiquette="D")
    d = dpe_valides_a(normaliser_dpe(pd.concat([dpe, extra]), {}))
    app, _ = rapprocher(filtrer_ventes(dvf), d)
    assert app.set_index("id_mutation").loc["2024-0003", "numero_dpe"] == "DPE0003"


def test_l93():
    lat, lon = l93_vers_wgs84(652000, 6862000)
    assert abs(lat - 48.85) < 0.05 and abs(lon - 2.35) < 0.05


def test_bilan_selection(resultat):
    ventes, app, _ = resultat
    b = bilan_selection(ventes, app.reset_index())
    assert set(b.groupe) == {"rapprochées", "non rapprochées"}
    assert b.n.sum() == len(ventes)
    assert {"code_departement", "prix_m2_median", "surface_mediane",
            "part_maisons_pct"} <= set(b.columns)
