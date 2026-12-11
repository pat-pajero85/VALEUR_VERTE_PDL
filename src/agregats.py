"""Agrégats par commune et EPCI : approche naïve et carte des passoires."""
import numpy as np
import pandas as pd

from src import config


def par_commune(ventes: pd.DataFrame, dpe: pd.DataFrame) -> pd.DataFrame:
    v = (ventes.groupby("code_commune")
               .agg(nom_commune=("nom_commune", "first"),
                    prix_m2_median=("prix_m2", "median"),
                    n_ventes=("id_mutation", "size")))
    d = (dpe.assign(fg=dpe.etiquette.isin(["F", "G"]), g=dpe.etiquette.eq("G"))
            .groupby("code_commune")
            .agg(n_dpe=("numero_dpe", "size"), n_fg=("fg", "sum"), n_g=("g", "sum")))
    c = v.join(d, how="outer").reset_index()
    for col in ("n_ventes", "n_dpe", "n_fg", "n_g"):
        c[col] = c[col].fillna(0).astype(int)
    c["departement"] = c.code_commune.str[:2]
    with np.errstate(divide="ignore", invalid="ignore"):
        c["part_fg_pct"] = (100 * c.n_fg / c.n_dpe.replace(0, np.nan)).round(1)
        c["part_g_pct"] = (100 * c.n_g / c.n_dpe.replace(0, np.nan)).round(1)
    c["affiche"] = c.n_dpe >= config.N_MIN_DPE_COMMUNE
    return c[["code_commune", "nom_commune", "departement", "prix_m2_median",
              "n_ventes", "n_dpe", "n_fg", "n_g", "part_fg_pct", "part_g_pct",
              "affiche"]]


def correlation_naive(communes: pd.DataFrame) -> dict | None:
    """Corrélation entre communes : part de F-G contre prix médian au m²."""
    c = communes[communes.affiche & (communes.n_ventes >= config.N_MIN_VENTES_COMMUNE)]
    c = c.dropna(subset=["prix_m2_median", "part_fg_pct"])
    if len(c) < 2:
        return None
    r = float(np.corrcoef(c.part_fg_pct, c.prix_m2_median)[0, 1])
    pente = float(np.polyfit(c.part_fg_pct, np.log(c.prix_m2_median), 1)[0])
    return {"pearson": round(r, 3),
            "pente_pct_par_point": round(100 * np.expm1(pente), 2),
            "n_communes": int(len(c))}


def par_epci(communes: pd.DataFrame, table_epci: pd.DataFrame) -> pd.DataFrame:
    """Parts de passoires par EPCI (table commune -> EPCI de l'INSEE)."""
    e = (communes.merge(table_epci, on="code_commune", how="inner")
                 .groupby(["code_epci", "nom_epci"])
                 .agg(n_dpe=("n_dpe", "sum"), n_fg=("n_fg", "sum"),
                      n_g=("n_g", "sum"), n_ventes=("n_ventes", "sum"))
                 .reset_index())
    e["part_fg_pct"] = (100 * e.n_fg / e.n_dpe.replace(0, np.nan)).round(1)
    e["part_g_pct"] = (100 * e.n_g / e.n_dpe.replace(0, np.nan)).round(1)
    e["affiche"] = e.n_dpe >= config.N_MIN_DPE_COMMUNE
    return e


def prix_par_etiquette(jeu: pd.DataFrame) -> pd.DataFrame:
    """Prix médian au m² OBSERVÉ des ventes rapprochées, par type de bien et étiquette,
    pour chaque département et la région ("Total"). Ce n'est pas un prix à caractéristiques
    égales : il mélange l'effet de l'étiquette avec ceux du lieu, de l'âge et de la taille.
    Masqué (NaN) sous config.N_MIN_CLASSE ventes."""
    region = jeu.assign(code_departement="Total")
    tout = pd.concat([jeu, region], ignore_index=True)
    p = (tout.groupby(["code_departement", "type_local", "etiquette"])
             .agg(prix_m2_median=("prix_m2", "median"), n=("prix_m2", "size"))
             .reset_index()
             .rename(columns={"type_local": "type_bien"}))
    p["prix_m2_median"] = p.prix_m2_median.round(0)
    p["affiche"] = p.n >= config.N_MIN_CLASSE
    p.loc[~p.affiche, "prix_m2_median"] = np.nan
    return p[["code_departement", "type_bien", "etiquette", "prix_m2_median", "n", "affiche"]]


def _avec_region(ventes: pd.DataFrame) -> pd.DataFrame:
    return pd.concat([ventes, ventes.assign(code_departement="Total")], ignore_index=True)


def prix_par_type(ventes: pd.DataFrame) -> pd.DataFrame:
    """Prix médian au m² et surface médiane de TOUTES les ventes, par département (et région
    "Total") et type de bien. Masqué sous config.N_MIN_CLASSE ventes."""
    p = (_avec_region(ventes).groupby(["code_departement", "type_local"])
            .agg(prix_m2_median=("prix_m2", "median"),
                 surface_mediane=("surface_reelle_bati", "median"),
                 n_ventes=("prix_m2", "size"))
            .reset_index().rename(columns={"type_local": "type_bien"}))
    p[["prix_m2_median", "surface_mediane"]] = p[["prix_m2_median", "surface_mediane"]].round(0)
    p["affiche"] = p.n_ventes >= config.N_MIN_CLASSE
    p.loc[~p.affiche, ["prix_m2_median", "surface_mediane"]] = np.nan
    return p[["code_departement", "type_bien", "prix_m2_median", "surface_mediane", "n_ventes", "affiche"]]


def prix_par_annee(ventes: pd.DataFrame) -> pd.DataFrame:
    """Prix médian au m² de toutes les ventes par département (et région), type de bien et année
    de vente. Masqué sous config.N_MIN_CLASSE ventes."""
    v = _avec_region(ventes).assign(annee=pd.to_datetime(ventes.date_mutation.tolist() * 2).year)
    p = (v.groupby(["code_departement", "type_local", "annee"])
          .agg(prix_m2_median=("prix_m2", "median"), n_ventes=("prix_m2", "size"))
          .reset_index().rename(columns={"type_local": "type_bien"}))
    p["prix_m2_median"] = p.prix_m2_median.round(0)
    p["affiche"] = p.n_ventes >= config.N_MIN_CLASSE
    p.loc[~p.affiche, "prix_m2_median"] = np.nan
    return p[["code_departement", "type_bien", "annee", "prix_m2_median", "n_ventes", "affiche"]]
