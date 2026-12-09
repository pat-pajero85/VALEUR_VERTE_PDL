# Guide Power BI — tableau de bord « Valeur verte »

Fichiers : `reports/powerbi/*.csv` (séparateur `;`, décimale `,`, UTF-8).
Thème : Affichage > Thèmes > Parcourir > `reports/Theme_DPE_pro.json` ; fond de page : `reports/fond_page.png` (Arrière-plan du canevas, Ajuster).
Fichier final : `reports/VALEUR_VERTE.pbix`.

## 0. Charger les données

Accueil > Obtenir les données > **Texte/CSV**, un fichier à la fois, pour les fichiers ci-dessous :

| Fichier | Sert à |
|---|---|
| `valeur_verte.csv` | Page 1, histogramme principal |
| `valeur_verte_departement.csv` | Page 1, tableau par département |
| `rapprochement.csv` | Page 1, encadré méthode |
| `indicateurs.csv` | Cartes (chiffres clés) |
| `communes.csv` | Pages 2 et 3 |
| `departements.csv` | Page 3 |
| `bilan_selection.csv` | Page 2 (biais de sélection) |

Pour chaque fichier : **Charger**. Vérifie dans la vue Données que `effet_pct`, `part_fg_pct` et
`prix_m2_median` sont bien des nombres décimaux, et que `code_commune` est en **Texte**.

Aucune relation n'est nécessaire entre les tables : supprime celles que Power BI crée
automatiquement (vue Modèle).

## 1. Mesures

Dans la table `indicateurs` (Nouvelle mesure, séparateur DAX « , ») :

```DAX
Taux rapprochement = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "taux_rapprochement_pct") / 100, "0,0 %")
Ventes rapprochées = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "ventes_rapprochees"), "# ##0")
Ventes étudiées = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "ventes_etudiees"), "# ##0")
Décote maison G = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "valeur_verte_maison_G_pct") / 100, "+0,0 %;-0,0 %")
Prime maison A = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "valeur_verte_maison_A_pct") / 100, "+0,0 %;-0,0 %")
Part passoires région = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "part_fg_region_pct") / 100, "0,0 %")
Corrélation naïve = FORMAT(CALCULATE(SUM(indicateurs[valeur]), indicateurs[indicateur] = "correlation_naive_pearson"), "0,00")
```

(FORMAT évite l'affichage automatique en « K ».)

## Page 1 — « Valeur verte »

1. **Titre** (zone de texte) : « Un logement bien classé se vend-il plus cher ? »
   Sous-titre : « Écart de prix au m² par rapport à un logement classé D, à surface, commune,
   époque de construction et date de vente égales — Pays de la Loire, ventes 2021-2025 ».
2. **Segment** : `valeur_verte[type_bien]`, style Vignette, sélection unique, Maison par défaut.
3. **Histogramme groupé** :
   - Axe X : `valeur_verte[etiquette]` (tri croissant A → G)
   - Axe Y : `effet_pct` (Somme)
   - Filtre du visuel : `affiche` = True
   - Couleurs : Mise en forme > Colonnes > fx > *Règles* sur `etiquette`… plus simple :
     Colonnes > **Afficher tout** puis une couleur par étiquette :
     A `#009C6D`, B `#52B153`, C `#A5CC74`, D `#F4E70F`, E `#F0B40F`, F `#EB8235`, G `#D7221F`.
   - Volet **Analyse** (loupe) > **Barres d'erreur** > Activé : limite supérieure `ic_haut_pct`,
     limite inférieure `ic_bas_pct` (Somme).
   - Étiquettes de données : activées.
4. **Cartes** (4) : `Décote maison G`, `Prime maison A`, `Ventes rapprochées`, `Taux rapprochement`.
5. **Matrice** (par département), table `valeur_verte_departement` :
   - Lignes : `code_departement` ; Colonnes : `etiquette` ; Valeurs : `effet_pct` (Somme)
   - Filtre : `type_bien` = Maison
   - Mise en forme conditionnelle > Couleur d'arrière-plan > dégradé rouge (min) → vert (max).
   - Les cases vides = moins de 100 ventes : c'est voulu.

## Page 2 — « Le piège de l'approche naïve »

1. **Titre** : « Comparer les communes entre elles exagère l'effet du DPE ».
2. **Nuage de points** (table `communes`) :
   - Axe X : `part_fg_pct` (**Moyenne**), Axe Y : `prix_m2_median` (**Moyenne**)
   - Valeurs : `nom_commune` ; Taille : `n_ventes`
   - Filtres : `affiche` = True et `n_ventes` ≥ 10
   - Volet Analyse > **Ligne de tendance** activée.
3. **Carte** : `Corrélation naïve`.
4. **Histogramme** du modèle (copie de celui de la page 1, filtré sur Maison) à droite du nuage.
5. **Zone de texte** explicative :
   « Entre communes, 10 points de passoires en plus vont avec environ 24 % de prix en moins.
   Mais les communes à passoires sont surtout rurales, où tout est moins cher. À caractéristiques
   égales dans une même commune, une maison G se vend 19,5 % moins cher qu'une D : l'effet réel
   du DPE, plus modeste. »
6. **Tableau** `bilan_selection` (code_departement, groupe, n, prix_m2_median, surface_mediane,
   part_maisons_pct) avec le titre « Les ventes rapprochées d'un DPE sont-elles représentatives ? ».

## Page 3 — « Où sont les passoires ? »

1. **Titre** : « Passoires thermiques (DPE F et G) par commune ».
2. **Carte** (visuel Carte ou Azure Maps) :
   - Latitude : `communes[lat_commune]`, Longitude : `communes[lon_commune]`
   - Taille de bulle : `n_dpe` ; Info-bulle : `nom_commune`, `part_fg_pct`, `n_dpe`
   - Couleur des bulles : fx > Dégradé sur `part_fg_pct` (Moyenne), jaune → rouge
   - Filtre : `affiche` = True
   - Si la carte ne s'affiche pas : Fichier > Options > Sécurité > cocher « Utiliser les visuels
     Carte et Carte choroplèthe ».
3. **Histogramme à barres** (table `departements`) : Axe `nom_departement`, valeur `part_fg_pct`.
4. **Cartes** : `Part passoires région`.
5. **Zone de texte** calendrier :
   « Location interdite : logements G depuis le 1er janvier 2025, F en 2028, E en 2034
   (loi Climat et résilience). »

## Captures pour le README

Fichier > Exporter > PDF n'est pas nécessaire : fais une capture de chaque page
(Windows + Maj + S), enregistrée dans `reports/captures/` sous
`page1_valeur_verte.png`, `page2_approche_naive.png`, `page3_passoires.png`.
