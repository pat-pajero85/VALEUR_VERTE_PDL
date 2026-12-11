import math

import pandas as pd

from src.agregats import correlation_naive, par_commune, par_epci, prix_par_etiquette, prix_par_type, prix_par_annee
from src.collecte_dvf import filtrer_ventes
from src.nettoyage_dpe import dpe_valides_a, normaliser_dpe


def _communes(dvf, dpe):
    return par_commune(filtrer_ventes(dvf), dpe_valides_a(normaliser_dpe(dpe, {})))


def test_parts(dvf, dpe):
    c = _communes(dvf, dpe).set_index("code_commune")
    assert c.loc["53130", "n_dpe"] == 5
    assert c.loc["53130", "part_fg_pct"] == 40.0
    assert c.loc["53130", "part_g_pct"] == 0.0
    assert c.loc["44109", "part_fg_pct"] == 0.0
    assert c.loc["53130", "nom_commune"] == "Laval"
    assert c.loc["53130", "departement"] == "53"


def test_seuil_affichage(dvf, dpe):
    c = _communes(dvf, dpe)
    assert not c.affiche.any()                     # 5 et 3 DPE < 30


def _fausses(n, affiche=True):
    return pd.DataFrame({"code_commune": [str(i) for i in range(n)],
                         "prix_m2_median": [2000 + 100 * i for i in range(n)],
                         "part_fg_pct": [10 + 5 * i for i in range(n)],
                         "n_ventes": [50] * n, "affiche": [affiche] * n})


def test_correlation():
    r = correlation_naive(_fausses(2))
    assert r["n_communes"] == 2 and math.isclose(r["pearson"], 1.0)
    assert r["pente_pct_par_point"] > 0
    assert correlation_naive(_fausses(1)) is None
    assert correlation_naive(_fausses(5, affiche=False)) is None


def test_epci(dvf, dpe):
    c = _communes(dvf, dpe)
    t = pd.DataFrame({"code_commune": ["53130", "44109"],
                      "code_epci": ["E1", "E2"], "nom_epci": ["Laval Agglo", "Nantes Métropole"]})
    e = par_epci(c, t).set_index("code_epci")
    assert e.loc["E1", "n_dpe"] == 5 and e.loc["E1", "part_fg_pct"] == 40.0
    assert e.loc["E2", "nom_epci"] == "Nantes Métropole"



def test_prix_par_etiquette():
    jeu = pd.DataFrame({
        "code_departement": ["53"] * 150 + ["44"] * 150,
        "type_local": ["Maison"] * 300,
        "etiquette": ["A"] * 120 + ["G"] * 30 + ["A"] * 150,
        "prix_m2": [2000.0] * 60 + [2200.0] * 60 + [900.0] * 30 + [3000.0] * 150,
    })
    p = prix_par_etiquette(jeu)
    assert list(p.columns) == ["code_departement", "type_bien", "etiquette", "prix_m2_median", "n", "affiche"]
    region = p[(p.code_departement == "Total") & (p.etiquette == "A")].iloc[0]
    assert region.n == 270 and region.prix_m2_median == 3000.0
    a53 = p[(p.code_departement == "53") & (p.etiquette == "A")].iloc[0]
    assert a53.prix_m2_median == 2100.0 and a53.affiche
    g53 = p[(p.code_departement == "53") & (p.etiquette == "G")].iloc[0]
    assert not g53.affiche and math.isnan(g53.prix_m2_median)     # moins de 100 ventes : masqué



def _ventes():
    return pd.DataFrame({
        "code_departement": ["72"] * 120 + ["44"] * 40,
        "type_local": ["Maison"] * 100 + ["Appartement"] * 20 + ["Maison"] * 40,
        "prix_m2": [1500.4] * 50 + [1700.0] * 50 + [2500.0] * 20 + [3000.0] * 40,
        "surface_reelle_bati": [100.0] * 100 + [50.0] * 20 + [120.0] * 40,
        "date_mutation": ["2022-03-01"] * 60 + ["2023-05-01"] * 60 + ["2023-06-01"] * 40,
    })


def test_prix_par_type():
    p = prix_par_type(_ventes())
    assert list(p.columns) == ["code_departement", "type_bien", "prix_m2_median", "surface_mediane", "n_ventes", "affiche"]
    m72 = p[(p.code_departement == "72") & (p.type_bien == "Maison")].iloc[0]
    assert m72.prix_m2_median == 1600 and m72.surface_mediane == 100 and m72.n_ventes == 100 and m72.affiche
    a72 = p[(p.code_departement == "72") & (p.type_bien == "Appartement")].iloc[0]
    assert not a72.affiche and math.isnan(a72.prix_m2_median)          # moins de 100 ventes
    assert p[(p.code_departement == "Total") & (p.type_bien == "Maison")].iloc[0].n_ventes == 140


def test_prix_par_annee():
    seul = prix_par_annee(_ventes())
    assert math.isnan(seul[(seul.code_departement == "Total") & (seul.annee == 2022)].prix_m2_median.iloc[0])  # 60 ventes : masqué
    p = prix_par_annee(pd.concat([_ventes(), _ventes()], ignore_index=True))
    assert list(p.columns) == ["code_departement", "type_bien", "annee", "prix_m2_median", "n_ventes", "affiche"]
    tot = p[(p.code_departement == "Total") & (p.type_bien == "Maison")].set_index("annee")
    assert tot.loc[2022, "n_ventes"] == 120 and tot.loc[2023, "n_ventes"] == 160
    assert tot.loc[2022, "prix_m2_median"] == 1500           # arrondi à l'euro
