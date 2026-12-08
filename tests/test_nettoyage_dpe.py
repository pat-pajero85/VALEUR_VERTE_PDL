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
