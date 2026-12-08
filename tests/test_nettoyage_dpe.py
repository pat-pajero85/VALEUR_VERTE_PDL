import pandas as pd

from src.nettoyage_dpe import dpe_valides_a, normaliser_dpe


def test_types_et_etiquettes(dpe):
    d = normaliser_dpe(dpe, {})
    assert set(d.type_bien) == {"Maison", "Appartement"}
    assert "DPE0099" not in set(d.numero_dpe)        # immeuble
    assert "DPE0098" not in set(d.numero_dpe)        # étiquette X
    assert pd.api.types.is_datetime64_any_dtype(d.date_dpe)
    assert d.set_index("numero_dpe").loc["DPE0001B", "cle_adresse"] == \
        "53130|12B|AVENUE DE LA REPUBLIQUE"


def test_renommage():
    brut = pd.DataFrame({"n": ["X1"], "d": ["2023-01-01"], "e": ["c"],
                         "t": ["Maison"], "s": ["90,5"], "p": ["2001-2005"],
                         "insee": ["53130"], "num": ["4"], "rue": ["Rue A"],
                         "x": ["420000"], "y": ["6780000"], "r": [None]})
    corr = {"n": "numero_dpe", "d": "date_dpe", "e": "etiquette",
            "t": "type_bien", "s": "surface", "p": "periode_construction",
            "insee": "code_commune", "num": "numero", "rue": "voie",
            "x": "x_l93", "y": "y_l93", "r": "numero_dpe_remplace"}
    d = normaliser_dpe(brut, corr)
    assert d.loc[0, "etiquette"] == "C"
    assert d.loc[0, "surface"] == 90.5
    assert d.loc[0, "x_l93"] == 420000.0


def test_dpe_remplace_retire(dpe):
    d = dpe_valides_a(normaliser_dpe(dpe, {}))
    assert "DPE0001A" not in set(d.numero_dpe)
    assert "DPE0001B" in set(d.numero_dpe)


def test_vrais_noms_ademe():
    from src.nettoyage_dpe import CORRESPONDANCE_DPE
    brut = pd.DataFrame({
        "numero_dpe": ["2653E0007337L"], "date_etablissement_dpe": ["2026-01-04"],
        "etiquette_dpe": ["E"], "type_batiment": ["appartement"],
        "surface_habitable_logement": ["74.5"], "periode_construction": ["avant 1948"],
        "code_insee_ban": ["53084"], "numero_voie_ban": ["34"],
        "nom_rue_ban": ["rue des Halles"], "identifiant_ban": ["53084_0640_00034_bis"],
        "coordonnee_cartographique_x_ban": ["404722.98"],
        "coordonnee_cartographique_y_ban": ["6757000.0"], "numero_dpe_remplace": [None]})
    d = normaliser_dpe(brut, CORRESPONDANCE_DPE)
    assert d.loc[0, "cle_adresse"] == "53084|34B|RUE DES HALLES"
    assert d.loc[0, "type_bien"] == "Appartement" and d.loc[0, "surface"] == 74.5


def test_identifiant_ban_sans_indice():
    from src.nettoyage_dpe import _numero_avec_indice
    r = _numero_avec_indice(pd.Series(["34", "7"]),
                            pd.Series(["53084_0640_00034", None]))
    assert list(r) == ["34", "7"]
