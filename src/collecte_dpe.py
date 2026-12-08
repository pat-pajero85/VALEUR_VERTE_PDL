"""Collecte des DPE « logements existants » (ADEME, API data-fair, sans clé).

Usage :
    python -m src.collecte_dpe              # 5 départements -> table dpe_brut
    python -m src.collecte_dpe --dep 53     # un seul département
    python -m src.collecte_dpe --dep 53 --apercu   # 100 lignes, tous champs
"""
import argparse
import json
import sqlite3
import time

import pandas as pd
import requests

from src import config

URL_DPE = "https://data.ademe.fr/data-fair/api/v1/datasets/dpe03existant/lines"
# À confirmer à la tâche 10 avec l'aperçu (dictionnaire de données ADEME)
CHAMP_DEPARTEMENT = "code_departement_ban"
# Champs utiles (vérifiés sur l'aperçu du 08/12/2026, 208 champs disponibles)
CHAMPS_DPE: list[str] = [
    "numero_dpe", "date_etablissement_dpe", "etiquette_dpe", "etiquette_ges",
    "type_batiment", "surface_habitable_logement", "periode_construction",
    "code_insee_ban", "code_departement_ban", "nom_commune_ban",
    "numero_voie_ban", "nom_rue_ban", "identifiant_ban", "score_ban",
    "coordonnee_cartographique_x_ban", "coordonnee_cartographique_y_ban",
    "numero_dpe_remplace",
]
TAILLE_PAGE = 10000
ESSAIS = 3


class ErreurCollecte(RuntimeError):
    pass


def _get(session, url, params, pause):
    for essai in range(1, ESSAIS + 1):
        r = session.get(url, params=params, timeout=120)
        if r.status_code == 429 or r.status_code >= 500:
            if essai == ESSAIS:
                raise ErreurCollecte(f"{url} : HTTP {r.status_code} après {ESSAIS} essais")
            time.sleep(pause * 5 * essai)
            continue
        r.raise_for_status()
        return r.json()


def telecharger_dpe(departement: str, session=None, pause: float = 1.0,
                    limite: int | None = None) -> pd.DataFrame:
    """Toutes les lignes DPE d'un département, en suivant la pagination."""
    session = session or requests.Session()
    params = {"qs": f'{CHAMP_DEPARTEMENT}:"{departement}"',
              "size": min(limite or TAILLE_PAGE, TAILLE_PAGE)}
    if CHAMPS_DPE:
        params["select"] = ",".join(CHAMPS_DPE)
    lignes, url = [], URL_DPE
    while url:
        page = _get(session, url, params, pause)
        lignes.extend(page.get("results", []))
        if limite and len(lignes) >= limite:
            lignes = lignes[:limite]
            break
        url, params = page.get("next"), None  # « next » contient déjà les paramètres
        if url:
            time.sleep(pause)
    return pd.DataFrame(lignes)


def enregistrer(df: pd.DataFrame, departement: str, base=config.BASE) -> None:
    base.parent.mkdir(parents=True, exist_ok=True)
    df = df.astype("string")  # schéma souple : les types sont fixés au nettoyage
    df["departement_collecte"] = departement
    with sqlite3.connect(base) as con:
        existe = con.execute("SELECT name FROM sqlite_master WHERE name='dpe_brut'").fetchone()
        if existe:
            con.execute("DELETE FROM dpe_brut WHERE departement_collecte = ?", (departement,))
            colonnes = [c[1] for c in con.execute("PRAGMA table_info(dpe_brut)")]
            for c in df.columns.difference(colonnes):
                con.execute(f'ALTER TABLE dpe_brut ADD COLUMN "{c}" TEXT')
        df.to_sql("dpe_brut", con, if_exists="append", index=False)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dep", choices=config.DEPARTEMENTS)
    p.add_argument("--apercu", action="store_true")
    a = p.parse_args()
    if a.apercu:
        global CHAMPS_DPE
        CHAMPS_DPE = []  # l'aperçu liste tous les champs
        df = telecharger_dpe(a.dep or "53", limite=100)
        sortie = config.DATA / "exploration" / "dpe_champs.json"
        sortie.parent.mkdir(parents=True, exist_ok=True)
        exemple = df.head(3).astype(str).to_dict(orient="records")
        sortie.write_text(json.dumps({"champs": list(df.columns), "exemples": exemple},
                                     ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(df.columns)} champs -> {sortie}")
        return
    for dep in [a.dep] if a.dep else config.DEPARTEMENTS:
        t0 = time.time()
        df = telecharger_dpe(dep)
        enregistrer(df, dep)
        print(f"DPE {dep} : {len(df):,} lignes ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
