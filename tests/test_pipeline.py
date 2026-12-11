import sqlite3

import pandas as pd
import pytest

from src import pipeline
from src.collecte_dvf import filtrer_ventes

ATTENDUS = ["prix_etiquette", "prix_type", "prix_annee", "valeur_verte", "valeur_verte_departement", "rapprochement",
            "bilan_selection", "communes", "epci", "indicateurs", "departements"]
INTERDITES = {"id_mutation", "adresse_nom_voie", "valeur_fonciere", "numero_dpe",
              "adresse_numero", "cle_adresse", "latitude", "longitude", "id_parcelle"}


@pytest.fixture
def sortie(tmp_path, dvf, dpe):
    base = tmp_path / "t.db"
    with sqlite3.connect(base) as con:
        filtrer_ventes(dvf).to_sql("dvf_ventes", con, index=False)
        dpe.astype("string").to_sql("dpe_brut", con, index=False)
    pipeline.executer(base=base, sortie=tmp_path / "reports", correspondance={})
    return tmp_path / "reports"


def _lire(sortie, nom):
    return pd.read_csv(sortie / "powerbi" / f"{nom}.csv", sep=";", decimal=",",
                       encoding="utf-8-sig", dtype={"code_commune": str})


def test_tous_les_exports(sortie):
    for nom in ATTENDUS:
        assert (sortie / "powerbi" / f"{nom}.csv").exists(), nom
    assert (sortie / "resultats.json").exists()


def test_aucune_donnee_individuelle(sortie):
    for nom in ATTENDUS:
        assert not INTERDITES & set(_lire(sortie, nom).columns), nom


def test_masquage_petites_communes(sortie):
    c = _lire(sortie, "communes")
    assert c.loc[~c.affiche, "part_fg_pct"].isna().all()
    assert c.loc[c.n_ventes < 10, "prix_m2_median"].isna().all()


def test_rapprochement_compteurs(sortie):
    r = _lire(sortie, "rapprochement")
    total = r[r.code_departement == "Total"].iloc[0]
    assert total.ventes == 9 and total.adresse == 3 and total.proximite == 1


def test_modeles_et_graphiques_volume(tmp_path):
    from tests.test_modele import _synthetique
    jeu = _synthetique()
    vv = pipeline._modeles(jeu)
    assert set(vv.type_bien) == {"Maison"} and len(vv) == 7
    par_dep = pipeline._modeles(jeu, par="code_departement")
    assert set(par_dep.code_departement) == {"53"}
    communes = pd.DataFrame({"part_fg_pct": [10.0, 20.0], "prix_m2_median": [2000, 1800],
                             "n_ventes": [50, 40], "affiche": [True, True]})
    deps = pd.DataFrame({"nom_departement": ["Mayenne"], "part_fg_pct": [18.0]})
    pipeline._graphiques(vv, communes, deps, tmp_path)
    assert (tmp_path / "valeur_verte.png").stat().st_size > 10_000


def test_communes_coordonnees(sortie):
    c = _lire(sortie, "communes").set_index("code_commune")
    assert 48.0 < c.loc["53130", "lat_commune"] < 48.2
    assert -0.9 < c.loc["53130", "lon_commune"] < -0.6
    assert c.loc["53130", "lieu"] == "Laval, Mayenne, France"


def test_indicateurs_a_plat(tmp_path):
    from tests.test_modele import _synthetique  # noqa: F401  (import vérifie le module)
    lignes = pipeline._a_plat({"a": 1, "correlation_naive": {"pearson": -0.4, "n": 3},
                               "vide": None})
    assert {"indicateur": "correlation_naive_pearson", "valeur": -0.4} in lignes
    assert all(l["indicateur"] != "vide" for l in lignes)


def test_noms_departements(sortie):
    for nom in ("valeur_verte_departement", "bilan_selection", "rapprochement"):
        d = _lire(sortie, nom)
        assert "nom_departement" in d.columns, nom
    r = _lire(sortie, "rapprochement").set_index("code_departement")
    assert r.loc["Total", "nom_departement"] == "Pays de la Loire"



def test_prix_etiquette_exporte(sortie):
    p = _lire(sortie, "prix_etiquette")
    assert {"code_departement", "nom_departement", "type_bien", "etiquette", "prix_m2_median", "n", "affiche"} <= set(p.columns)
    assert "Total" in set(p.code_departement.astype(str))
