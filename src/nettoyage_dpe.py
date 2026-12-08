"""Nettoyage des DPE bruts : noms de colonnes communs, types, DPE remplacés."""
import pandas as pd

from src import config
from src.adresses import normaliser_adresse

# Noms réels ADEME -> noms du projet (aperçu du 08/12/2026)
CORRESPONDANCE_DPE: dict[str, str] = {
    "numero_dpe": "numero_dpe",
    "date_etablissement_dpe": "date_dpe",
    "etiquette_dpe": "etiquette",
    "type_batiment": "type_bien",
    "surface_habitable_logement": "surface",
    "periode_construction": "periode_construction",
    "code_insee_ban": "code_commune",
    "numero_voie_ban": "numero",
    "nom_rue_ban": "voie",
    "coordonnee_cartographique_x_ban": "x_l93",
    "coordonnee_cartographique_y_ban": "y_l93",
    "numero_dpe_remplace": "numero_dpe_remplace",
}

COLONNES = ["numero_dpe", "date_dpe", "etiquette", "type_bien", "surface",
            "periode_construction", "code_commune", "numero", "voie",
            "x_l93", "y_l93", "numero_dpe_remplace"]


def _nombre(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype("string").str.replace(",", ".", regex=False),
                         errors="coerce")


def _numero_avec_indice(numero: pd.Series, identifiant_ban: pd.Series) -> pd.Series:
    """L'identifiant BAN « insee_voie_numéro[_indice] » porte l'indice (bis, ter…)."""
    parties = identifiant_ban.astype("string").str.split("_")
    indice = parties.str[3].fillna("")
    num = pd.to_numeric(parties.str[2], errors="coerce")
    avec = num.map(lambda n: "" if pd.isna(n) else str(int(n))) + " " + indice
    return avec.str.strip().where(num.notna(), numero)


def normaliser_dpe(brut: pd.DataFrame, correspondance: dict[str, str]) -> pd.DataFrame:
    d = brut.rename(columns=correspondance)
    manquantes = set(COLONNES) - set(d.columns)
    if manquantes:
        raise KeyError(f"Colonnes DPE absentes : {sorted(manquantes)}")
    if "identifiant_ban" in d.columns:
        d["numero"] = _numero_avec_indice(d.numero, d.identifiant_ban)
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
