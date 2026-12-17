import cnstats
import cnstats.zbcode


def test_import():
    assert cnstats is not None
    assert callable(cnstats.stats)
    assert callable(cnstats.get_reg)
    assert callable(cnstats.get_tree)
    assert callable(cnstats.get_indicators)
    assert callable(cnstats.search)
    assert callable(cnstats.query_es_data)
    assert issubclass(cnstats.CNStatsError, RuntimeError)


def test_version():
    assert isinstance(cnstats.__version__, str)
    assert len(cnstats.__version__) > 0
    assert cnstats.zbcode is not None
