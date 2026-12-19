import importlib
import json
import sys

from cnstats import ALIASES, list_aliases, resolve_alias, stats
from cnstats.__main__ import _resolve_dbcode, main


def test_resolve_alias_case_insensitive_and_unknown():
    entry = resolve_alias('GDP')
    assert entry is not None
    assert entry['dbcode'] == 'hgjd'
    assert entry['cid'] == ALIASES['gdp']['cid']
    assert resolve_alias('nonexistent_alias') is None


def test_list_aliases_returns_all_entries():
    items = list_aliases()
    assert len(items) == len(ALIASES)
    keys = {item['alias'] for item in items}
    assert {'m2', 'cpi', 'ppi', 'pmi', 'retail', 'industry', 'gdp', 'fs_cpi', 'cs_cpi'} <= keys


def test_stats_resolves_alias_and_default_dbcode(monkeypatch):
    stats_mod = importlib.import_module('cnstats.stats')
    captured = []

    def fake_query_es_data(cid, indicator_ids=None, dts=None, das=None, dbcode='hgyd', **kwargs):
        captured.append((cid, dbcode, dts))
        return [{'code': '202501SS', 'values': [{'i_showname': 'GDP', '_id': 'id1', 'value': 100}]}]

    monkeypatch.setattr(stats_mod, 'query_es_data', fake_query_es_data)

    rows = stats('gdp', '2025Q1')
    assert len(rows) == 1
    assert captured[-1] == (ALIASES['gdp']['cid'], 'hgjd', ['202501SS'])

    # 显式传入 dbcode 时保留显式值
    stats('m2', '202601', dbcode='hgyd')
    assert captured[-1] == (ALIASES['m2']['cid'], 'hgyd', ['202601MM'])


def test_cli_resolve_dbcode_and_list_aliases(capsys, monkeypatch):
    assert _resolve_dbcode(None, None, zbcode='gdp') == 'hgjd'
    assert _resolve_dbcode(None, '全国', zbcode='gdp') == 'hgjd'
    assert _resolve_dbcode(None, None, zbcode='cpi') == 'hgyd'
    assert _resolve_dbcode(None, 'all', zbcode='cs_cpi') == 'csyd'
    assert _resolve_dbcode(None, '北京', zbcode='cs_cpi') == 'csyd'
    assert _resolve_dbcode('hgnd', None, zbcode='gdp') == 'hgnd'

    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--list-aliases', '--format', 'json'])
    main()
    parsed = json.loads(capsys.readouterr().out)
    assert len(parsed) == len(ALIASES)
    assert any(item['别名'] == 'gdp' and item['数据库'] == 'hgjd' for item in parsed)
