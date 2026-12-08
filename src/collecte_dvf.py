"""Collecte et filtrage des ventes DVF géolocalisées (Etalab).

Usage : python -m src.collecte_dvf   -> table dvf_ventes (une ligne par vente)
"""
import sqlite3
import time

import pandas as pd

from src import config
from src.adresses import normaliser_adresse

HABITATION = ("Maison", "Appartement")
COLONNES = ["id_mutation", "date_mutation", "code_departement", "code_commune",
            "nom_commune", "adresse_numero", "adresse_suffixe",
            "adresse_nom_voie", "type_local", "surface_reelle_bati",
            "nombre_pieces_principales", "valeur_fonciere", "longitude",
            "latitude", "id_parcelle", "prix_m2", "cle_adresse"]
TEXTE = {"id_mutation": str, "code_commune": str, "code_departement": str,
         "id_parcelle": str, "adresse_suffixe": str, "code_postal": str}


def url_dvf(annee: int, dep: str) -> str:
    return f"https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/departements/{dep}.csv.gz"


def filtrer_ventes(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par mutation « Vente » contenant exactement un logement."""
    df = df[df.nature_mutation == "Vente"]
    df = df[(df.date_mutation >= config.DATE_MIN) & (df.date_mutation <= config.DATE_MAX)]
    hab = df[df.type_local.isin(HABITATION)].drop_duplicates(
        ["id_mutation", "id_parcelle", "type_local", "surface_reelle_bati",
         "nombre_pieces_principales"])
    n = hab.groupby("id_mutation").size()
    hab = hab[hab.id_mutation.isin(n[n == 1].index)].copy()

    hab["valeur_fonciere"] = pd.to_numeric(hab.valeur_fonciere, errors="coerce")
    hab["surface_reelle_bati"] = pd.to_numeric(hab.surface_reelle_bati, errors="coerce")
    hab = hab[(hab.valeur_fonciere > 0) & (hab.surface_reelle_bati > 0)]
    hab["prix_m2"] = hab.valeur_fonciere / hab.surface_reelle_bati
    hab = hab[hab.prix_m2.between(config.PRIX_M2_MIN, config.PRIX_M2_MAX)]

    cles = [hab.code_departement, hab.type_local]
    taille = hab.groupby(cles).prix_m2.transform("size")
    bas = hab.groupby(cles).prix_m2.transform(lambda x: x.quantile(0.01))
    haut = hab.groupby(cles).prix_m2.transform(lambda x: x.quantile(0.99))
    garde = (taille < config.N_MIN_PERCENTILES) | hab.prix_m2.between(bas, haut)
    hab = hab[garde].copy()

    suffixe = hab.adresse_suffixe.fillna("").astype(str)
    numero = hab.adresse_numero.map(
        lambda x: "" if pd.isna(x) else str(int(float(x))))
    hab["cle_adresse"] = [normaliser_adresse(n + s if n else None, v, c)
                          for n, s, v, c in zip(numero, suffixe,
                                                hab.adresse_nom_voie, hab.code_commune)]
    return hab[COLONNES].reset_index(drop=True)


def telecharger(annee: int, dep: str) -> pd.DataFrame:
    return pd.read_csv(url_dvf(annee, dep), dtype=TEXTE, low_memory=False)


def main():
    morceaux = []
    for dep in config.DEPARTEMENTS:
        for annee in config.ANNEES_DVF:
            t0 = time.time()
            brut = telecharger(annee, dep)
            ventes = filtrer_ventes(brut)
            morceaux.append(ventes)
            print(f"DVF {dep} {annee} : {len(brut):,} lignes -> {len(ventes):,} ventes "
                  f"({time.time() - t0:.0f} s)")
    tout = pd.concat(morceaux, ignore_index=True)
    config.BASE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(config.BASE) as con:
        tout.to_sql("dvf_ventes", con, if_exists="replace", index=False)
    print(f"Total : {len(tout):,} ventes dans {config.BASE}")


if __name__ == "__main__":
    main()
