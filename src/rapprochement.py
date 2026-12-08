"""Rapprochement des ventes DVF avec leur DPE.

1. Par adresse normalisée (+ type, surface ±10 %, fenêtre de dates).
2. Pour les ventes sans candidat : par proximité (≤ 50 m, + type,
   surface ±5 %, fenêtre de dates).
Seuls les appariements univoques sont gardés.
"""
import numpy as np
import pandas as pd
from pyproj import Transformer
from sklearn.neighbors import BallTree

from src import config

_VERS_WGS84 = Transformer.from_crs("EPSG:2154", "EPSG:4326", always_xy=True)
RAYON_TERRE_M = 6_371_000


def l93_vers_wgs84(x, y):
    """Lambert 93 -> (latitude, longitude). Accepte scalaires ou tableaux."""
    lon, lat = _VERS_WGS84.transform(x, y)
    return lat, lon


def _filtre_candidats(c: pd.DataFrame, tolerance: float) -> pd.DataFrame:
    ecart = (c.surface - c.surface_reelle_bati).abs() / c.surface_reelle_bati
    jours = (c.date_vente - c.date_dpe).dt.days
    return c[(ecart <= tolerance) & jours.between(-config.JOURS_APRES, config.JOURS_AVANT)]


def _univoques(c: pd.DataFrame, plus_recent_maison: bool):
    """Retourne (appariements, id des ventes ambiguës)."""
    if c.empty:
        return c, set()
    if plus_recent_maison:
        # Une maison = un logement par adresse : on garde son DPE le plus récent
        maisons = c[c.type_local == "Maison"].sort_values("date_dpe")
        maisons = maisons.drop_duplicates("id_mutation", keep="last")
        c = pd.concat([maisons, c[c.type_local != "Maison"]])
    par_vente = c.groupby("id_mutation").numero_dpe.transform("nunique")
    par_dpe = c.groupby("numero_dpe").id_mutation.transform("nunique")
    ok = (par_vente == 1) & (par_dpe == 1)
    ambigues = set(c.loc[~ok, "id_mutation"]) - set(c.loc[ok, "id_mutation"])
    return c[ok], ambigues


def _par_adresse(v, d):
    c = v.dropna(subset=["cle_adresse"]).merge(
        d.dropna(subset=["cle_adresse"]),
        left_on=["cle_adresse", "type_local"], right_on=["cle_adresse", "type_bien"])
    c = _filtre_candidats(c, config.TOL_SURFACE_ADRESSE)
    return _univoques(c, plus_recent_maison=True)


def _par_proximite(v, d):
    d = d.dropna(subset=["x_l93", "y_l93"]).reset_index(drop=True)
    v = v.dropna(subset=["latitude", "longitude"]).reset_index(drop=True)
    if d.empty or v.empty:
        return v.iloc[:0], set()
    lat, lon = l93_vers_wgs84(d.x_l93.to_numpy(), d.y_l93.to_numpy())
    arbre = BallTree(np.radians(np.c_[lat, lon]), metric="haversine")
    voisins = arbre.query_radius(
        np.radians(v[["latitude", "longitude"]].to_numpy(dtype=float)),
        r=config.DISTANCE_MAX_M / RAYON_TERRE_M)
    paires = [(i, j) for i, js in enumerate(voisins) for j in js]
    if not paires:
        return v.iloc[:0], set()
    iv, jd = map(list, zip(*paires))
    c = pd.concat([v.iloc[iv].reset_index(drop=True),
                   d.iloc[jd].drop(columns="cle_adresse").reset_index(drop=True)], axis=1)
    c = c[c.type_local == c.type_bien]
    c = _filtre_candidats(c, config.TOL_SURFACE_PROXIMITE)
    return _univoques(c, plus_recent_maison=False)


def rapprocher(ventes: pd.DataFrame, dpe: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    v = ventes.copy()
    v["date_vente"] = pd.to_datetime(v.date_mutation)
    v["surface_reelle_bati"] = pd.to_numeric(v.surface_reelle_bati)
    d = dpe.copy()
    d["date_dpe"] = pd.to_datetime(d.date_dpe)

    app1, amb1 = _par_adresse(v, d)
    reste = v[~v.id_mutation.isin(set(app1.id_mutation) | amb1)]
    libres = d[~d.numero_dpe.isin(set(app1.numero_dpe))]
    app2, amb2 = _par_proximite(reste, libres)

    app1 = app1.assign(methode="adresse")
    app2 = app2.assign(methode="proximite")
    garder = ["id_mutation", "numero_dpe", "etiquette", "periode_construction",
              "date_dpe", "methode"]
    app = pd.concat([app1[garder], app2[garder]], ignore_index=True)
    ambigues = (amb1 | amb2) - set(app.id_mutation)
    compte = {"ventes": len(v), "adresse": len(app1), "proximite": len(app2),
              "ambigues": len(ambigues),
              "sans_dpe": len(v) - len(app) - len(ambigues)}
    return app, compte


def bilan_selection(ventes: pd.DataFrame, appariees: pd.DataFrame) -> pd.DataFrame:
    """Compare ventes rapprochées et non rapprochées (biais de sélection)."""
    v = ventes.assign(groupe=np.where(ventes.id_mutation.isin(appariees.id_mutation),
                                      "rapprochées", "non rapprochées"),
                      maison=ventes.type_local.eq("Maison"))
    return (v.groupby(["code_departement", "groupe"])
              .agg(n=("id_mutation", "size"),
                   prix_m2_median=("prix_m2", "median"),
                   surface_mediane=("surface_reelle_bati", "median"),
                   part_maisons_pct=("maison", lambda s: round(100 * s.mean(), 1)))
              .reset_index())
