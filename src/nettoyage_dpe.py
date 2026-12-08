"""Nettoyage des DPE bruts : noms de colonnes communs, types, DPE remplacés."""
import pandas as pd

from src import config
from src.adresses import normaliser_adresse

# Noms réels ADEME -> noms du projet. Fixé à la tâche 10 après l'aperçu.
CORRESPONDANCE_DPE: dict[str, str] = {}

COLONNES = ["numero_dpe", "date_dpe", "etiquette", "type_bien", "surface",
            "periode_construction", "code_commune", "numero", "voie",
            "x_l93", "y_l93", "numero_dpe_remplace"]


def _nombre(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype("string").str.replace(",", ".", regex=False),
                         errors="coerce")


def normaliser_dpe(brut: pd.DataFrame, correspondance: dict[str, str]) -> pd.DataFrame:
    d = brut.rename(columns=correspondance)
    manquantes = set(COLONNES) - set(d.columns)
    if manquantes:
        raise KeyError(f"Colonnes DPE absentes : {sorted(manquantes)}")
    d = d[COLONNES].copy()
    t = d.type_bien.astype("string").str.lower().str.strip()
    d["type_bien"] = t.map({"maison": "Maison", "appartement": "Appartement"})
    d["etiquette"] = d.etiquette.astype("string").str.upper().str.strip()
    d["date_dpe"] = pd.to_datetime(d.date_dpe, errors="coerce")
    for c in ("surface", "x_l93", "y_l93"):
        d[c] = _nombre(d[c])
    d["code_commune"] = d.code_commune.astype("string").str.zfill(5)
    d = d[d.type_bien.notna() & d.etiquette.isin(config.ETIQUETTES)
          & d.date_dpe.notna() & (d.surface > 0)]
    d["cle_adresse"] = [normaliser_adresse(n, v, c) for n, v, c in
                        zip(d.numero, d.voie, d.code_commune)]
    return d.reset_index(drop=True)


def dpe_valides_a(dpe: pd.DataFrame) -> pd.DataFrame:
    """Retire les DPE remplacés par un DPE plus récent."""
    remplaces = set(dpe.numero_dpe_remplace.dropna().astype(str)) - {""}
    return dpe[~dpe.numero_dpe.astype(str).isin(remplaces)].reset_index(drop=True)
