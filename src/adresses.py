"""Normalisation des adresses pour rapprocher DVF et DPE."""
import math
import re
import unicodedata

ABREVIATIONS = {
    "AV": "AVENUE", "AVE": "AVENUE", "BD": "BOULEVARD", "BLD": "BOULEVARD",
    "R": "RUE", "CHE": "CHEMIN", "CHEM": "CHEMIN", "PL": "PLACE",
    "IMP": "IMPASSE", "RTE": "ROUTE", "ALL": "ALLEE", "SQ": "SQUARE",
    "LOT": "LOTISSEMENT", "ST": "SAINT", "STE": "SAINTE", "FG": "FAUBOURG",
    "QU": "QUAI", "CRS": "COURS", "PROM": "PROMENADE", "RES": "RESIDENCE",
}
INDICES = {"BIS": "B", "TER": "T", "QUATER": "Q", "QUINQUIES": "C"}


def _texte(valeur) -> str:
    if valeur is None or (isinstance(valeur, float) and math.isnan(valeur)):
        return ""
    if isinstance(valeur, float) and valeur.is_integer():
        valeur = int(valeur)
    s = unicodedata.normalize("NFKD", str(valeur))
    s = "".join(c for c in s if not unicodedata.combining(c)).upper()
    return " ".join(re.sub(r"[^A-Z0-9 ]", " ", s).split())


def _numero(valeur) -> str:
    s = _texte(valeur).replace(" ", "")
    m = re.fullmatch(r"(\d+)([A-Z]*)", s)
    if not m:
        return ""
    chiffres, indice = m.groups()
    return str(int(chiffres)) + INDICES.get(indice, indice[:1])


def _voie(valeur) -> str:
    mots = _texte(valeur).split()
    return " ".join(ABREVIATIONS.get(m, m) for m in mots)


def normaliser_adresse(numero, voie, code_insee) -> str | None:
    """Clé « insee|numéro+indice|voie » ou None si numéro ou voie manque."""
    num, nom = _numero(numero), _voie(voie)
    if not num or not nom:
        return None
    return f"{code_insee}|{num}|{nom}"
