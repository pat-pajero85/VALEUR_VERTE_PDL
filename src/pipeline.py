"""Chaîne complète : base SQLite -> exports Power BI, graphiques, résultats.

Usage : python -m src.pipeline
"""
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src import config  # noqa: E402
from src.agregats import correlation_naive, par_commune, par_epci, prix_par_etiquette, prix_par_annee, prix_par_type  # noqa: E402
from src.modele import estimer_valeur_verte  # noqa: E402
from src.nettoyage_dpe import CORRESPONDANCE_DPE, dpe_valides_a, normaliser_dpe  # noqa: E402
from src.rapprochement import bilan_selection, l93_vers_wgs84, rapprocher  # noqa: E402

N_MIN_MODELE = 500      # ventes rapprochées minimum pour estimer un modèle
TYPES = ("Maison", "Appartement")
COULEURS_DPE = {"A": "#009C6D", "B": "#52B153", "C": "#A5CC74", "D": "#F4E70F",
                "E": "#F0B40F", "F": "#EB8235", "G": "#D7221F"}


def _csv(df: pd.DataFrame, chemin: Path) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(chemin, sep=";", decimal=",", index=False, encoding="utf-8-sig")


def _modeles(jeu: pd.DataFrame, par: str | None = None) -> pd.DataFrame:
    morceaux = []
    groupes = jeu.groupby(par) if par else [("Pays de la Loire", jeu)]
    for cle, g in groupes:
        for t in TYPES:
            if (g.type_local == t).sum() < N_MIN_MODELE:
                continue
            r = estimer_valeur_verte(g, t).assign(type_bien=t)
            if par:
                r[par] = cle
            morceaux.append(r)
    colonnes = (([par] if par else []) + ["type_bien", "etiquette", "effet_pct",
                "ic_bas_pct", "ic_haut_pct", "n", "affiche"])
    return pd.concat(morceaux)[colonnes] if morceaux else pd.DataFrame(columns=colonnes)


def _graphiques(vv, communes, deps, sortie):
    sortie.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, t in zip(axes, TYPES):
        d = vv[(vv.type_bien == t) & vv.affiche]
        ax.bar(d.etiquette, d.effet_pct, color=[COULEURS_DPE[e] for e in d.etiquette],
               yerr=[d.effet_pct - d.ic_bas_pct, d.ic_haut_pct - d.effet_pct], capsize=3)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"{t}s")
        ax.set_xlabel("Étiquette DPE")
    axes[0].set_ylabel("Écart de prix au m² vs classe D (%)")
    fig.suptitle("Valeur verte à caractéristiques égales — Pays de la Loire, 2021-2025")
    fig.tight_layout()
    fig.savefig(sortie / "valeur_verte.png", dpi=150)
    plt.close(fig)

    c = communes[communes.affiche & (communes.n_ventes >= config.N_MIN_VENTES_COMMUNE)]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(c.part_fg_pct, c.prix_m2_median, s=np.sqrt(c.n_ventes) * 2, alpha=0.5)
    ax.set_xlabel("Part de DPE F-G dans la commune (%)")
    ax.set_ylabel("Prix médian au m² (€)")
    ax.set_title("Approche naïve : comparaison entre communes")
    fig.tight_layout()
    fig.savefig(sortie / "naif_vs_modele.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.barh(deps.nom_departement, deps.part_fg_pct, color=COULEURS_DPE["F"])
    ax.set_xlabel("Part de DPE F-G (%)")
    ax.set_title("Passoires thermiques par département")
    fig.tight_layout()
    fig.savefig(sortie / "passoires_departements.png", dpi=150)
    plt.close(fig)


def _a_plat(indicateurs: dict) -> list[dict]:
    """Indicateurs en format long (un dict imbriqué devient plusieurs lignes)."""
    lignes = []
    for k, v in indicateurs.items():
        if isinstance(v, dict):
            lignes += [{"indicateur": f"{k}_{k2}", "valeur": v2} for k2, v2 in v.items()]
        elif v is not None:
            lignes.append({"indicateur": k, "valeur": v})
    return lignes


def executer(base: Path = config.BASE, sortie: Path = config.REPORTS,
             correspondance: dict | None = None, table_epci: Path | None = None) -> dict:
    correspondance = CORRESPONDANCE_DPE if correspondance is None else correspondance
    with sqlite3.connect(base) as con:
        ventes = pd.read_sql("SELECT * FROM dvf_ventes", con,
                             dtype={"code_commune": str, "code_departement": str})
        brut = pd.read_sql("SELECT * FROM dpe_brut", con)
    dpe = dpe_valides_a(normaliser_dpe(brut, correspondance))
    dpe["departement"] = dpe.code_commune.str[:2]

    # Rapprochement département par département
    apps, comptes = [], []
    for dep, v in ventes.groupby("code_departement"):
        app, c = rapprocher(v, dpe[dpe.departement == dep])
        apps.append(app)
        comptes.append({"code_departement": dep, **c})
    app = pd.concat(apps, ignore_index=True)
    rap = pd.DataFrame(comptes)
    total = rap.drop(columns="code_departement").sum()
    rap = pd.concat([rap, pd.DataFrame([{"code_departement": "Total", **total}])],
                    ignore_index=True)
    rap["taux_pct"] = (100 * (rap.adresse + rap.proximite) / rap.ventes).round(1)

    jeu = ventes.merge(app, on="id_mutation")
    vv = _modeles(jeu)
    vv_dep = _modeles(jeu, par="code_departement")
    bilan = bilan_selection(ventes, app)
    prix = prix_par_etiquette(jeu)
    prix_type = prix_par_type(ventes)
    prix_annee = prix_par_annee(ventes)

    communes = par_commune(ventes, dpe)
    # Centre de chaque commune = médiane des points DPE (pour la carte Power BI)
    lat, lon = l93_vers_wgs84(dpe.x_l93.to_numpy(), dpe.y_l93.to_numpy())
    centres = (dpe.assign(lat_commune=lat, lon_commune=lon)
                  .groupby("code_commune")[["lat_commune", "lon_commune"]].median()
                  .round(4).reset_index())
    communes = communes.merge(centres, on="code_commune", how="left")
    communes["lieu"] = (communes.nom_commune.fillna("") + ", "
                        + communes.departement.map(config.NOMS_DEPARTEMENTS).fillna("")
                        + ", France")
    epci = (par_epci(communes, pd.read_csv(table_epci, dtype=str, sep=None, engine="python"))
            if table_epci and Path(table_epci).exists()
            else pd.DataFrame(columns=["code_epci", "nom_epci", "n_dpe", "n_ventes",
                                       "part_fg_pct", "part_g_pct", "affiche"]))
    correlation = correlation_naive(communes)

    deps = (dpe.assign(fg=dpe.etiquette.isin(["F", "G"]), g=dpe.etiquette.eq("G"))
               .groupby("departement")
               .agg(n_dpe=("numero_dpe", "size"), part_fg_pct=("fg", "mean"),
                    part_g_pct=("g", "mean"))
               .join(ventes.groupby("code_departement")
                           .agg(n_ventes=("id_mutation", "size"),
                                prix_m2_median=("prix_m2", "median")))
               .reset_index(names="code_departement"))
    deps[["part_fg_pct", "part_g_pct"]] = (100 * deps[["part_fg_pct", "part_g_pct"]]).round(1)
    deps["nom_departement"] = deps.code_departement.map(config.NOMS_DEPARTEMENTS)

    # Masquage avant diffusion (seuils de la spec, aucune vente isolée)
    communes_pub = communes.drop(columns=["n_fg", "n_g"]).copy()
    communes_pub.loc[~communes_pub.affiche, ["part_fg_pct", "part_g_pct"]] = np.nan
    communes_pub.loc[communes_pub.n_ventes < config.N_MIN_VENTES_COMMUNE,
                     "prix_m2_median"] = np.nan
    epci_pub = epci.drop(columns=["n_fg", "n_g"], errors="ignore").copy()
    epci_pub.loc[~epci_pub.affiche.astype(bool), ["part_fg_pct", "part_g_pct"]] = np.nan
    for t in (vv, vv_dep):
        t.loc[~t.affiche.astype(bool), ["effet_pct", "ic_bas_pct", "ic_haut_pct"]] = np.nan

    noms = {**config.NOMS_DEPARTEMENTS, "Total": "Pays de la Loire"}
    for t in (rap, bilan, vv_dep, prix, prix_type, prix_annee):
        if "code_departement" in t.columns:
            t["nom_departement"] = t.code_departement.astype(str).map(noms)

    tot = rap.iloc[-1]
    indicateurs = {
        "ventes_etudiees": int(tot.ventes),
        "ventes_rapprochees": int(tot.adresse + tot.proximite),
        "taux_rapprochement_pct": float(tot.taux_pct),
        "dpe_valides": int(len(dpe)),
        "part_fg_region_pct": round(100 * dpe.etiquette.isin(["F", "G"]).mean(), 1) if len(dpe) else None,
        "correlation_naive": correlation,
    }
    for _, r in vv[vv.affiche.astype(bool)].iterrows():
        indicateurs[f"valeur_verte_{r.type_bien.lower()}_{r.etiquette}_pct"] = float(r.effet_pct)

    pbi = sortie / "powerbi"
    exports = {"valeur_verte": vv, "valeur_verte_departement": vv_dep,
               "rapprochement": rap, "bilan_selection": bilan,
               "prix_etiquette": prix, "prix_type": prix_type, "prix_annee": prix_annee, "communes": communes_pub, "epci": epci_pub, "departements": deps,
               "indicateurs": pd.DataFrame(_a_plat(indicateurs))}
    for nom, df in exports.items():
        _csv(df, pbi / f"{nom}.csv")
    (sortie / "resultats.json").write_text(
        json.dumps({"indicateurs": indicateurs,
                    "rapprochement": rap.to_dict(orient="records"),
                    "valeur_verte": vv.to_dict(orient="records")},
                   ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    _graphiques(vv, communes_pub, deps, sortie)
    return indicateurs


def main():
    epci = config.DATA / "epci.csv"
    ind = executer(table_epci=epci)
    print(json.dumps(ind, ensure_ascii=False, indent=1))
    if ind["taux_rapprochement_pct"] < 20:
        print("ATTENTION : taux de rapprochement < 20 %, à diagnostiquer avant d'aller plus loin.")


if __name__ == "__main__":
    main()
