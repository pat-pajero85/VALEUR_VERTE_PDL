import numpy as np
import pandas as pd

from src.collecte_dvf import filtrer_ventes, url_dvf
from tests.fixtures.generer_fixture import LAVAL, _ligne_dvf


def test_url():
    assert url_dvf(2023, "53") == \
        "https://files.data.gouv.fr/geo-dvf/latest/csv/2023/departements/53.csv.gz"


def test_filtres_fixture(dvf):
    v = filtrer_ventes(dvf)
    ids = set(v.id_mutation)
    assert "2023-0002" not in ids          # 2 appartements
    assert "2024-0003" in ids              # maison + dépendance
    assert "2024-0004" not in ids          # échange
    assert "2021-0011" not in ids          # avant juillet 2021
    assert v.id_mutation.is_unique
    m3 = v.set_index("id_mutation").loc["2024-0003"]
    assert m3.prix_m2 == 3500
    assert m3.type_local == "Maison"
    assert v.set_index("id_mutation").loc["2023-0001"].cle_adresse == \
        "53130|12B|AVENUE DE LA REPUBLIQUE"


def test_bornes_et_percentiles():
    rng = np.random.default_rng(0)
    L = [_ligne_dvf(f"2023-{i:05d}", "2023-05-01", LAVAL, i, None, "RUE A",
                    "Maison", 100, 4, float(v), 48.07, -0.77)
         for i, v in enumerate(rng.normal(200000, 20000, 200))]
    L.append(_ligne_dvf("2023-99998", "2023-05-01", LAVAL, 1, None, "RUE B",
                        "Maison", 100, 4, 500000.0, 48.07, -0.77))   # 5000 €/m², hors p99
    L.append(_ligne_dvf("2023-99999", "2023-05-01", LAVAL, 2, None, "RUE B",
                        "Maison", 100, 4, 1.0, 48.07, -0.77))        # 0,01 €/m²
    v = filtrer_ventes(pd.DataFrame(L))
    assert "2023-99998" not in set(v.id_mutation)
    assert "2023-99999" not in set(v.id_mutation)
    assert 190 <= len(v) <= 200


def test_petit_groupe_garde_ses_extremes(dvf):
    v = filtrer_ventes(dvf)
    assert "2025-0010" in set(v.id_mutation)   # 5000 €/m², groupe < 100
