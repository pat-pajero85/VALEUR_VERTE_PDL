"""Paramètres du projet « valeur verte » (voir docs/superpowers/specs)."""
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "data"
BASE = DATA / "valeur_verte.db"
REPORTS = RACINE / "reports"
POWERBI = REPORTS / "powerbi"

# Pays de la Loire
DEPARTEMENTS = ["44", "49", "53", "72", "85"]
NOMS_DEPARTEMENTS = {"44": "Loire-Atlantique", "49": "Maine-et-Loire",
                     "53": "Mayenne", "72": "Sarthe", "85": "Vendée"}

# Ventes étudiées (DPE nouvelle méthode depuis le 1er juillet 2021)
DATE_MIN = "2021-07-01"
DATE_MAX = "2025-12-31"
ANNEES_DVF = [2021, 2022, 2023, 2024, 2025]

# Rapprochement vente <-> DPE
TOL_SURFACE_ADRESSE = 0.10
TOL_SURFACE_PROXIMITE = 0.05
DISTANCE_MAX_M = 50
JOURS_AVANT = 730
JOURS_APRES = 31

# Garde-fous de prix (au m²) avant le filtre par percentiles
PRIX_M2_MIN = 200
PRIX_M2_MAX = 15000
N_MIN_PERCENTILES = 100

# Diffusion
CLASSE_REF = "D"
ETIQUETTES = list("ABCDEFG")
N_MIN_CLASSE = 100
N_MIN_DPE_COMMUNE = 30
N_MIN_VENTES_COMMUNE = 10
