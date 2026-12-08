# Démarrage

Commandes à lancer dans **Git Bash**, depuis le dossier du projet.

## 1. Récupérer le projet et installer l'environnement

```bash
git clone https://github.com/pat-pajero85/VALEUR_VERTE_PDL.git
cd VALEUR_VERTE_PDL
python -m venv mon_env
source mon_env/Scripts/activate
pip install -r requirements.txt
python -m pytest -q          # doit afficher « passed », aucun « failed »
```

## 2. Aperçu des champs DPE (quelques secondes)

```bash
python -m src.collecte_dpe --dep 53 --apercu
```

Crée `data/exploration/dpe_champs.json` : la liste des champs réels de la base ADEME.
Ces noms servent à remplir `CHAMPS_DPE` (src/collecte_dpe.py) et `CORRESPONDANCE_DPE`
(src/nettoyage_dpe.py).

## 3. Collecte complète (longue : prévoir 30 à 90 minutes)

```bash
python -m src.collecte_dvf      # ventes 2021-2025, 5 départements
python -m src.collecte_dpe      # DPE, 5 départements
```

Facultatif, pour la carte par intercommunalité : enregistrer dans `data/epci.csv` la table
INSEE « composition communale des EPCI » avec les colonnes `code_commune`, `code_epci`,
`nom_epci`.

## 4. Analyse

```bash
python -m src.pipeline
```

Les résultats sont écrits dans `reports/` :
- `resultats.json` ;
- les graphiques PNG ;
- `powerbi/*.csv` pour le tableau de bord.

Le dossier `data/` n'est jamais envoyé sur GitHub : il contient des ventes individuelles.
