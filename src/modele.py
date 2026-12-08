"""Modèle hédonique : écart de prix au m² par étiquette DPE, référence D."""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from patsy import dmatrices

from src import config

N_MIN_COMMUNE = 5


def preparer(df: pd.DataFrame, type_bien: str, effet_fixe: str) -> pd.DataFrame:
    d = df[df.type_local == type_bien].copy()
    d = d.dropna(subset=["prix_m2", "etiquette", "surface_reelle_bati",
                         "nombre_pieces_principales", "date_mutation"])
    d["periode_construction"] = d.periode_construction.fillna("inconnue").astype(str)
    d["trimestre"] = pd.PeriodIndex(pd.to_datetime(d.date_mutation), freq="Q").astype(str)
    taille = d.groupby(effet_fixe)[effet_fixe].transform("size")
    d["zone"] = np.where(taille >= N_MIN_COMMUNE, d[effet_fixe].astype(str),
                         "dep" + d.code_departement.astype(str))
    d["grappe"] = pd.factorize(d.code_commune)[0]
    return d


def estimer_valeur_verte(df: pd.DataFrame, type_bien: str,
                         effet_fixe: str = "code_commune") -> pd.DataFrame:
    d = preparer(df, type_bien, effet_fixe)
    ref = config.CLASSE_REF
    formule = (f"np.log(prix_m2) ~ C(etiquette, Treatment('{ref}'))"
               " + np.log(surface_reelle_bati) + nombre_pieces_principales"
               " + C(periode_construction) + C(trimestre)")
    y, X = dmatrices(formule, data=d, return_type="dataframe")
    # Effet fixe « zone » absorbé par centrage intra-zone (Frisch-Waugh) :
    # évite une matrice de ~1 300 indicatrices de communes.
    zone = d.loc[y.index, "zone"]
    X = X.drop(columns="Intercept")
    y_c = y - y.groupby(zone).transform("mean")
    X_c = X - X.groupby(zone).transform("mean")
    X_c = X_c.loc[:, X_c.abs().sum() > 1e-9]
    res = sm.OLS(y_c, X_c).fit(cov_type="cluster",
                               cov_kwds={"groups": d.loc[y.index, "grappe"]})
    ic = res.conf_int()
    effectifs = d.etiquette.value_counts()
    lignes = []
    for e in config.ETIQUETTES:
        n = int(effectifs.get(e, 0))
        if n == 0:
            continue
        nom = f"C(etiquette, Treatment('{ref}'))[T.{e}]"
        if e == ref:
            b = bas = haut = 0.0
        elif nom not in res.params:   # classe sans variation intra-commune
            b = bas = haut = np.nan
            n = 0
        else:
            b, (bas, haut) = res.params[nom], ic.loc[nom]
        lignes.append({"etiquette": e,
                       "effet_pct": round(100 * np.expm1(b), 1),
                       "ic_bas_pct": round(100 * np.expm1(bas), 1),
                       "ic_haut_pct": round(100 * np.expm1(haut), 1),
                       "n": n, "affiche": n >= config.N_MIN_CLASSE})
    return pd.DataFrame(lignes)
