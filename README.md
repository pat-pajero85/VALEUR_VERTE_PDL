# Valeur verte des logements en Pays de la Loire

**Un logement bien classé au DPE se vend-il plus cher qu'une passoire thermique, à caractéristiques égales ?**

Analyse de **246 453 ventes** de logements (DVF, juillet 2021 – décembre 2025) rapprochées de
**831 312 diagnostics de performance énergétique** (ADEME) dans les cinq départements des Pays de la Loire.

*Projet personnel de portfolio — Patrick MWANIA MAZEMBE, data analyst.*

![Valeur verte](reports/captures/page1_valeur_verte.png)

## Résultats clés

**Écart de prix au m² par rapport à un logement classé D**, à surface, commune, époque de construction et
trimestre de vente égaux (intervalle de confiance à 95 %) :

| Étiquette | Maisons | Appartements |
|---|---|---|
| A | **+13,4 %** (+11,7 ; +15,2) | effectif insuffisant |
| B | +8,9 % (+7,6 ; +10,3) | +4,8 % (+0,7 ; +9,1) |
| C | +4,6 % (+3,8 ; +5,4) | +2,7 % (+1,2 ; +4,2) |
| D | référence | référence |
| E | −7,5 % (−8,3 ; −6,6) | −4,6 % (−5,8 ; −3,3) |
| F | −14,8 % (−15,9 ; −13,8) | −9,7 % (−11,9 ; −7,3) |
| G | **−19,5 %** (−21,1 ; −17,8) | **−11,0 %** (−14,5 ; −7,4) |

- **L'écart est plus fort là où le marché est détendu.** Une maison G se vend 26 % moins cher qu'une D en
  Mayenne et en Sarthe, contre 15 % en Loire-Atlantique, où la demande absorbe davantage les biens à rénover.
- **La comparaison naïve exagère l'effet.** Entre communes, la corrélation entre part de passoires et prix
  médian est de −0,48 : 10 points de passoires en plus vont avec environ 24 % de prix en moins. Mais cet écart
  reflète surtout l'opposition entre zones rurales (beaucoup de passoires, prix bas) et villes, pas l'effet
  propre de l'étiquette, que le modèle isole.
- **Passoires thermiques :** 8,2 % des DPE de la région sont classés F ou G, de 6,7 % en Loire-Atlantique à
  10,9 % en Mayenne. Depuis le 1er janvier 2025, les logements G ne peuvent plus être mis en location ; les F
  suivront en 2028 et les E en 2034 (loi Climat et résilience).

| Le piège de l'approche naïve | Où sont les passoires ? |
|---|---|
| ![Approche naïve](reports/captures/page2_approche_naive.png) | ![Passoires](reports/captures/page3_passoires.png) |

## Méthode

1. **Collecte** (`src/collecte_dvf.py`, `src/collecte_dpe.py`) — fichiers DVF géolocalisés d'Etalab par
   département et année ; API data-fair de l'ADEME (DPE logements existants depuis juillet 2021), paginée.
2. **Nettoyage** — mutations de type « Vente » contenant **un seul logement** (pour ne pas répartir un prix
   global), prix au m² aberrants exclus (bornes 200–15 000 € puis percentiles 1–99 par département et type) ;
   DPE remplacés retirés, étiquettes et types normalisés.
3. **Rapprochement vente ↔ DPE** (`src/rapprochement.py`) — les deux bases n'ont aucun identifiant commun :
   - par **adresse normalisée** (abréviations, accents, indices bis/ter tirés de l'identifiant BAN), même type,
     surface à ±10 %, DPE établi entre 24 mois avant et 1 mois après la vente ;
   - à défaut, par **proximité** (≤ 50 m, recherche BallTree), surface à ±5 % ;
   - seuls les appariements **univoques** sont gardés ; les cas ambigus (deux appartements identiques à la même
     adresse, par exemple) sont écartés et comptés.
4. **Modèle hédonique** (`src/modele.py`) — moindres carrés sur log(prix/m²) : étiquette (référence D),
   log(surface), nombre de pièces, période de construction, effet fixe commune (absorbé par centrage
   intra-commune), trimestre de vente ; erreurs robustes regroupées par commune ; un modèle par type de bien.
5. **Agrégats et exports** (`src/agregats.py`, `src/pipeline.py`) — indicateurs par commune et département,
   CSV pour Power BI, graphiques.

### Rapprochement obtenu

| Département | Ventes | Par adresse | Par proximité | Ambiguës | Sans DPE | Taux |
|---|---|---|---|---|---|---|
| 44 Loire-Atlantique | 92 880 | 23 814 | 4 288 | 18 417 | 46 361 | 30,3 % |
| 49 Maine-et-Loire | 45 472 | 10 303 | 3 064 | 6 783 | 25 322 | 29,4 % |
| 53 Mayenne | 19 607 | 5 139 | 967 | 1 328 | 12 173 | 31,1 % |
| 72 Sarthe | 35 433 | 8 771 | 1 672 | 4 257 | 20 733 | 29,5 % |
| 85 Vendée | 53 061 | 15 174 | 2 564 | 4 738 | 30 585 | 33,4 % |
| **Total** | **246 453** | **63 201** | **12 555** | **35 523** | **135 174** | **30,7 %** |

## Limites

- **Biais de sélection.** Les ventes rapprochées comptent plus de maisons (ex. 68,6 % contre 57,2 % en
  Loire-Atlantique) et des surfaces un peu plus grandes ; leurs prix au m² médians restent proches (voir
  `reports/powerbi/bilan_selection.csv`). Les résultats valent d'abord pour les maisons.
- **Écart, pas causalité.** Le modèle compare des biens semblables sur les caractéristiques observées ; l'état
  général, la vue ou les travaux récents ne sont pas mesurés et peuvent être corrélés à l'étiquette.
- **Petits effectifs.** Les coefficients fondés sur moins de 100 ventes ne sont pas affichés (appartements A,
  plusieurs classes d'appartements hors Loire-Atlantique).
- **Données personnelles.** DVF contient des informations à caractère personnel : seuls des résultats agrégés
  sont publiés ici (communes de moins de 10 ventes : prix masqué ; moins de 30 DPE : parts masquées). Les données
  individuelles restent dans `data/`, exclu du dépôt. Un test vérifie qu'aucun export ne contient d'adresse,
  de prix individuel ou d'identifiant.

## Reproduire l'analyse

```bash
python -m venv mon_env && source mon_env/Scripts/activate   # Windows / Git Bash
pip install -r requirements.txt
python -m pytest -q                 # 44 tests sur données fictives
python -m src.collecte_dvf          # ~2 min
python -m src.collecte_dpe          # ~15 min
python -m src.pipeline              # rapprochement, modèle, exports
```

Détails : [docs/01_demarrage.md](docs/01_demarrage.md) · tableau de bord :
[docs/02_guide_power_bi.md](docs/02_guide_power_bi.md) · fichier `reports/VALEUR_VERTE.pbix`
(thème `reports/Theme_DPE_pro.json`, fond `reports/fond_page.png`).

## Structure

```
src/        collecte, nettoyage, rapprochement, modèle, agrégats, pipeline
tests/      48 tests pytest sur données fictives (cas pièges du rapprochement)
reports/    résultats agrégés : CSV Power BI, graphiques, tableau de bord, captures
            (dont prix médians au m² par type, par année et par étiquette DPE,
             masqués sous 100 ventes)
docs/       guides de démarrage et Power BI
```

## Sources

- DGFiP / Etalab — *Demandes de valeurs foncières géolocalisées*, data.gouv.fr (Licence Ouverte 2.0).
- ADEME — *DPE Logements existants (depuis juillet 2021)*, data.ademe.fr (Licence Ouverte 2.0).
- Service-public.fr — calendrier d'interdiction de location des passoires thermiques.

**Stack :** Python (pandas, statsmodels, scikit-learn, pyproj, matplotlib), SQLite, pytest, Power BI.
