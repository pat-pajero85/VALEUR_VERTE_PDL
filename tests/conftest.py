import pytest

from tests.fixtures.generer_fixture import dpe_fictif, dvf_fictif


@pytest.fixture
def dvf():
    return dvf_fictif()


@pytest.fixture
def dpe():
    return dpe_fictif()
