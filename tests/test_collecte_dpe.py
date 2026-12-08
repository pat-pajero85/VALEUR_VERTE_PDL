from unittest import mock

from src import collecte_dpe


def _reponse(code, json=None):
    r = mock.Mock(status_code=code)
    r.json.return_value = json or {}
    r.raise_for_status = mock.Mock(
        side_effect=None if code < 400 else Exception(code))
    return r


def test_pagination():
    s = mock.Mock()
    s.get.side_effect = [
        _reponse(200, {"total": 5, "next": "https://x/page2",
                       "results": [{"a": i} for i in range(3)]}),
        _reponse(200, {"total": 5, "results": [{"a": i} for i in (3, 4)]}),
    ]
    df = collecte_dpe.telecharger_dpe("53", session=s, pause=0)
    assert len(df) == 5
    assert s.get.call_count == 2
    premier = s.get.call_args_list[0]
    assert '"53"' in premier.kwargs["params"]["qs"]


def test_reessai_429():
    s = mock.Mock()
    s.get.side_effect = [
        _reponse(429),
        _reponse(200, {"total": 1, "results": [{"a": 1}]}),
    ]
    df = collecte_dpe.telecharger_dpe("53", session=s, pause=0)
    assert len(df) == 1 and s.get.call_count == 2


def test_echec_apres_3_essais():
    s = mock.Mock()
    s.get.side_effect = [_reponse(503)] * 3
    try:
        collecte_dpe.telecharger_dpe("53", session=s, pause=0)
    except collecte_dpe.ErreurCollecte:
        pass
    else:
        raise AssertionError("ErreurCollecte attendue")
    assert s.get.call_count == 3


def test_apercu_limite():
    s = mock.Mock()
    s.get.side_effect = [
        _reponse(200, {"total": 10**6, "next": "https://x/p2",
                       "results": [{"a": i} for i in range(100)]}),
    ]
    df = collecte_dpe.telecharger_dpe("53", session=s, pause=0, limite=100)
    assert len(df) == 100 and s.get.call_count == 1
