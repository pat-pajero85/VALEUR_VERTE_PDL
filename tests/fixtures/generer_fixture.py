"""Données fictives reproduisant les cas pièges du rapprochement.

Aucune donnée réelle : adresses, prix et numéros sont inventés.
"""
import pandas as pd
from pyproj import Transformer

_VERS_L93 = Transformer.from_crs("EPSG:4326", "EPSG:2154", always_xy=True)

LAVAL = ("53130", "Laval", "53")
NANTES = ("44109", "Nantes", "44")


def _ligne_dvf(idm, date, commune, num, suffixe, voie, type_local, surface,
               pieces, valeur, lat, lon, nature="Vente", parcelle=None):
    code, nom, dep = commune
    return {
        "id_mutation": idm, "date_mutation": date, "nature_mutation": nature,
        "valeur_fonciere": valeur, "adresse_numero": num,
        "adresse_suffixe": suffixe, "adresse_nom_voie": voie,
        "code_commune": code, "nom_commune": nom, "code_departement": dep,
        "id_parcelle": parcelle or f"{code}000AB{idm[-4:]}",
        "type_local": type_local, "surface_reelle_bati": surface,
        "nombre_pieces_principales": pieces,
        "longitude": lon, "latitude": lat,
    }


def dvf_fictif() -> pd.DataFrame:
    L = []
    # M1 : « 12B » côté DVF, « 12 bis » côté DPE -> adresse
    L.append(_ligne_dvf("2023-0001", "2023-05-10", LAVAL, 12, "B",
                        "AV DE LA REPUBLIQUE", "Maison", 85, 4, 170000,
                        48.0700, -0.7700))
    # M2 : deux appartements dans la même mutation -> exclue
    for s in (40, 55):
        L.append(_ligne_dvf("2023-0002", "2023-06-01", LAVAL, 8, None,
                            "RUE DES LILAS", "Appartement", s, 2, 210000,
                            48.0710, -0.7710))
    # M3 : maison + dépendance -> gardée, rapprochée par adresse
    L.append(_ligne_dvf("2024-0003", "2024-02-20", NANTES, 3, None,
                        "BD JEAN JAURES", "Maison", 100, 5, 350000,
                        47.2200, -1.5500))
    L.append(_ligne_dvf("2024-0003", "2024-02-20", NANTES, 3, None,
                        "BD JEAN JAURES", "Dépendance", None, 0, 350000,
                        47.2200, -1.5500))
    # M4 : échange -> exclue
    L.append(_ligne_dvf("2024-0004", "2024-03-01", NANTES, 9, None,
                        "RUE CREBILLON", "Appartement", 50, 2, 200000,
                        47.2130, -1.5600, nature="Echange"))
    # M5a / M5b : deux appartements identiques à la même adresse -> ambigus
    for idm in ("2022-0051", "2022-0052"):
        L.append(_ligne_dvf(idm, "2022-09-15", LAVAL, 5, None, "RUE DU PONT",
                            "Appartement", 45, 2, 95000, 48.0720, -0.7720))
    # M6 : sans numéro, DPE à ~40 m -> proximité
    L.append(_ligne_dvf("2023-0006", "2023-10-02", LAVAL, None, None,
                        "LIEU DIT LA HAIE", "Maison", 60, 3, 120000,
                        48.0800, -0.7800))
    # M7 : sans numéro, DPE à ~60 m -> non rapprochée
    L.append(_ligne_dvf("2023-0007", "2023-10-03", LAVAL, None, None,
                        "LIEU DIT LE BOIS", "Maison", 70, 3, 130000,
                        48.0900, -0.7900))
    # M8 : DPE 800 jours avant -> non rapprochée
    L.append(_ligne_dvf("2024-0008", "2024-06-01", NANTES, 20, None,
                        "RUE DE STRASBOURG", "Appartement", 70, 3, 280000,
                        47.2150, -1.5520))
    # M9 : DPE 20 jours après -> rapprochée
    L.append(_ligne_dvf("2024-0009", "2024-06-10", NANTES, 22, None,
                        "RUE DE STRASBOURG", "Appartement", 30, 1, 150000,
                        47.2152, -1.5522))
    # M10 : vente sans DPE
    L.append(_ligne_dvf("2025-0010", "2025-01-15", NANTES, 1, None,
                        "PL ROYALE", "Appartement", 90, 4, 450000,
                        47.2140, -1.5590))
    # M11 : vente avant juillet 2021 -> hors période
    L.append(_ligne_dvf("2021-0011", "2021-03-01", LAVAL, 2, None,
                        "RUE DU PONT", "Maison", 90, 4, 150000,
                        48.0721, -0.7721))
    return pd.DataFrame(L)


def _l93(lat, lon):
    x, y = _VERS_L93.transform(lon, lat)
    return round(x, 1), round(y, 1)


def _dpe(num, date, etiq, type_bat, surface, commune, numero, voie, lat, lon,
         remplace=None, periode="1948-1974"):
    x, y = _l93(lat, lon)
    return {"numero_dpe": num, "date_dpe": date, "etiquette": etiq,
            "type_bien": type_bat, "surface": surface,
            "periode_construction": periode, "code_commune": commune[0],
            "numero": numero, "voie": voie, "x_l93": x, "y_l93": y,
            "numero_dpe_remplace": remplace}


def dpe_fictif() -> pd.DataFrame:
    """DPE aux noms de colonnes normalisés, valeurs brutes (types en minuscules)."""
    D = [
        # M1 : ancien DPE G remplacé par un DPE E
        _dpe("DPE0001A", "2022-06-01", "G", "maison", 80, LAVAL, "12 bis",
             "Avenue de la République", 48.0700, -0.7700),
        _dpe("DPE0001B", "2023-01-15", "E", "maison", 80, LAVAL, "12 bis",
             "Avenue de la République", 48.0700, -0.7700, remplace="DPE0001A"),
        # M3
        _dpe("DPE0003", "2023-12-01", "C", "maison", 102, NANTES, "3",
             "Bd Jean Jaurès", 47.2200, -1.5500),
        # M5 : deux DPE identiques à la même adresse
        _dpe("DPE0051", "2022-05-01", "F", "appartement", 45, LAVAL, "5",
             "Rue du Pont", 48.0720, -0.7720),
        _dpe("DPE0052", "2022-05-02", "F", "appartement", 45, LAVAL, "5",
             "Rue du Pont", 48.0720, -0.7720),
        # M6 : ~40 m au nord (0,00036° de latitude ≈ 40 m)
        _dpe("DPE0006", "2023-09-01", "D", "maison", 61, LAVAL, "4",
             "Chemin de la Haie", 48.08036, -0.7800),
        # M7 : ~60 m au nord
        _dpe("DPE0007", "2023-09-01", "D", "maison", 70, LAVAL, "6",
             "Chemin du Bois", 48.09054, -0.7900),
        # M8 : 800 jours avant la vente du 2024-06-01
        _dpe("DPE0008", "2022-03-24", "B", "appartement", 70, NANTES, "20",
             "Rue de Strasbourg", 47.2150, -1.5520),
        # M9 : 20 jours après la vente du 2024-06-10
        _dpe("DPE0009", "2024-06-30", "A", "appartement", 30, NANTES, "22",
             "Rue de Strasbourg", 47.2152, -1.5522),
        # Bâtiment entier : exclu du nettoyage
        _dpe("DPE0099", "2023-01-01", "C", "immeuble", 900, NANTES, "30",
             "Rue de Strasbourg", 47.2160, -1.5530),
        # Étiquette invalide : exclue
        _dpe("DPE0098", "2023-01-01", "X", "maison", 90, NANTES, "31",
             "Rue de Strasbourg", 47.2161, -1.5531),
    ]
    return pd.DataFrame(D)
