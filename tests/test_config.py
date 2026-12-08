from src import config


def test_constantes():
    assert config.DEPARTEMENTS == ["44", "49", "53", "72", "85"]
    assert config.CLASSE_REF == "D"
    assert config.DISTANCE_MAX_M == 50
    assert config.JOURS_AVANT == 730 and config.JOURS_APRES == 31
    assert config.N_MIN_CLASSE == 100 and config.N_MIN_DPE_COMMUNE == 30
    assert config.BASE.name == "valeur_verte.db"
