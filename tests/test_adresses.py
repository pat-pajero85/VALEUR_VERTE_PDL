from src.adresses import normaliser_adresse


def test_indice_et_abreviation():
    a = normaliser_adresse("12 bis", "Av. de la République", "53130")
    b = normaliser_adresse("12B", "AVENUE DE LA REPUBLIQUE", "53130")
    assert a == b == "53130|12B|AVENUE DE LA REPUBLIQUE"


def test_boulevard_entier():
    assert normaliser_adresse(3, "Bd Jean Jaurès", "44109").endswith(
        "|3|BOULEVARD JEAN JAURES")


def test_numero_float_pandas():
    assert normaliser_adresse(3.0, "Rue X", "44109") == "44109|3|RUE X"


def test_manquants():
    assert normaliser_adresse(None, "Rue X", "44109") is None
    assert normaliser_adresse(float("nan"), "Rue X", "44109") is None
    assert normaliser_adresse(4, None, "44109") is None
    assert normaliser_adresse(4, "  ", "44109") is None


def test_ter_et_saint():
    assert normaliser_adresse("7 ter", "R St Jean", "49007") == \
        "49007|7T|RUE SAINT JEAN"
