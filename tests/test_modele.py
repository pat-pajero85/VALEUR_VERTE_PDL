import numpy as np
import pandas as pd
import pytest

from src.modele import estimer_valeur_verte

VRAIS = {"A": 0.0, "B": 0.10, "C": 0.05, "D": 0.0, "E": -0.04, "F": -0.08, "G": -0.15}


def _synthetique(n=3000, n_a=50, seed=1):
    rng = np.random.default_rng(seed)
    poids = np.array([0, 15, 20, 25, 20, 10, 10], dtype=float)
    etiq = rng.choice(list("ABCDEFG"), size=n - n_a, p=poids / poids.sum())
    etiq = np.r_[etiq, ["A"] * n_a]
    commune = rng.integers(0, 40, n)
    surface = rng.uniform(30, 180, n)
    periode = rng.choice(["avant 1948", "1948-1974", "1975-2000", "après 2000"], n)
    date = pd.Timestamp("2022-01-01") + pd.to_timedelta(rng.integers(0, 1400, n), "D")
    effet_commune = rng.normal(0, 0.3, 40)[commune]
    log_prix = (7.8 + effet_commune - 0.2 * np.log(surface)
                + np.log1p(pd.Series(etiq).map(VRAIS).to_numpy())
                + rng.normal(0, 0.2, n))
    return pd.DataFrame({
        "prix_m2": np.exp(log_prix), "etiquette": etiq,
        "surface_reelle_bati": surface,
        "nombre_pieces_principales": (surface // 25).astype(int),
        "periode_construction": periode,
        "code_commune": [f"53{c:03d}" for c in commune],
        "code_departement": "53", "date_mutation": date.strftime("%Y-%m-%d"),
        "type_local": "Maison"})


@pytest.fixture(scope="module")
def resultat():
    return estimer_valeur_verte(_synthetique(), "Maison").set_index("etiquette")


def test_retrouve_les_vrais_effets(resultat):
    assert abs(resultat.loc["G", "effet_pct"] - (-15)) <= 3
    assert abs(resultat.loc["B", "effet_pct"] - 10) <= 3
    assert resultat.loc["G", "ic_bas_pct"] < resultat.loc["G", "effet_pct"] < \
        resultat.loc["G", "ic_haut_pct"]


def test_reference_d(resultat):
    assert resultat.loc["D", "effet_pct"] == 0
    assert resultat.loc["D", "n"] > 0


def test_petite_classe_non_affichee(resultat):
    assert resultat.loc["A", "n"] == 50
    assert not resultat.loc["A", "affiche"]
    assert resultat.loc["G", "affiche"]


def test_filtre_type():
    df = _synthetique()
    df.loc[:99, "type_local"] = "Appartement"
    r = estimer_valeur_verte(df, "Maison")
    assert r.n.sum() == len(df) - 100


def test_communes_rares_regroupees():
    df = _synthetique()
    df.loc[0, "code_commune"] = "53999"   # commune à 1 vente
    estimer_valeur_verte(df, "Maison")    # ne doit pas planter
