import json
import sys

import pytest
import requests

from cnstats.__main__ import main
from cnstats.common import (
    clear_tree_cache,
    close_sessions,
    get_cache_dir,
    get_session,
    query_tree,
    request_json,
)
from cnstats.zbcode import get_tree, search


class _DummyResponse:
    def __init__(self, json_data, status_code=200):
        self.status_code = status_code
        self._json_data = json_data
        self.text = json.dumps(json_data, ensure_ascii=False)
        self.headers = {'Content-Type': 'application/json'}

    @property
    def ok(self):
        return 200 <= self.status_code < 400

    def json(self):
        return self._json_data


@pytest.fixture(autouse=True)
def _isolated_env(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CACHE_HOME', str(tmp_path / 'cache'))
    close_sessions()
    yield
    close_sessions()


def test_get_session_reuses_and_isolates_by_trust_env_and_verify():
    s1 = get_session(trust_env=False, verify=True)
    s2 = get_session(trust_env=False, verify=True)
    s3 = get_session(trust_env=True, verify=True)
    s4 = get_session(trust_env=False, verify=False)
    s5 = get_session(trust_env=False, verify='/tmp/custom-ca.pem')

    assert s1 is s2
    assert s1 is not s3
    assert s1 is not s4
    assert s1 is not s5
    assert s4 is not s5
    assert s1.trust_env is False
    assert s3.trust_env is True

    close_sessions()
    s6 = get_session(trust_env=False, verify=True)
    assert s6 is not s1


def test_request_json_reuses_session(monkeypatch):
    seen_sessions = []

    def fake_request(self, **kwargs):
        seen_sessions.append(self)
        return _DummyResponse({'success': True, 'data': []})

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    request_json('GET', 'new/queryIndexTreeAsync')
    request_json('GET', 'new/queryIndicatorsByCid')

    assert len(seen_sessions) == 2
    assert seen_sessions[0] is seen_sessions[1]


def test_query_tree_uses_local_cache_and_normalizes_dbcode(monkeypatch):
    calls = []
    sample = [{'_id': 'node1', 'name': '价格指数', 'isLeaf': False}]

    def fake_request_json(method, endpoint, params=None, **kwargs):
        calls.append((method, endpoint, params))
        return {'success': True, 'data': sample}

    monkeypatch.setattr('cnstats.common.request_json', fake_request_json)

    r1 = query_tree(pid='root-a', dbcode='hgyd')
    r2 = query_tree(pid='root-a', dbcode='1')

    assert r1 == sample
    assert r2 == sample
    assert len(calls) == 1
    assert (get_cache_dir() / 'tree_1.json').exists()


def test_query_tree_bypass_and_refresh_cache(monkeypatch):
    calls = []

    def fake_request_json(method, endpoint, params=None, **kwargs):
        calls.append(params)
        return {'success': True, 'data': [{'_id': f'n{len(calls)}', 'name': '节点', 'isLeaf': False}]}

    monkeypatch.setattr('cnstats.common.request_json', fake_request_json)

    first = query_tree(pid='p1', dbcode='hgyd')
    second = query_tree(pid='p1', dbcode='hgyd', use_cache=False)
    third = query_tree(pid='p1', dbcode='hgyd')

    assert len(calls) == 2
    assert first[0]['_id'] == 'n1'
    assert second[0]['_id'] == 'n2'
    assert third[0]['_id'] == 'n2'


def test_query_tree_refetches_when_expired(monkeypatch):
    now = [1000.0]
    calls = []

    monkeypatch.setattr('cnstats.common.time.time', lambda: now[0])

    def fake_request_json(method, endpoint, params=None, **kwargs):
        calls.append(1)
        return {'success': True, 'data': [{'_id': f'v{len(calls)}', 'name': '节点', 'isLeaf': True}]}

    monkeypatch.setattr('cnstats.common.request_json', fake_request_json)

    assert query_tree(pid='p1', dbcode='hgyd', cache_ttl=60)[0]['_id'] == 'v1'
    now[0] = 1059.0
    assert query_tree(pid='p1', dbcode='hgyd', cache_ttl=60)[0]['_id'] == 'v1'
    now[0] = 1061.0
    assert query_tree(pid='p1', dbcode='hgyd', cache_ttl=60)[0]['_id'] == 'v2'
    assert len(calls) == 2


def test_query_tree_handles_corrupted_cache_and_empty_data(monkeypatch):
    cache_path = get_cache_dir() / 'tree_1.json'
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text('{not valid json', encoding='utf-8')

    calls = []

    def fake_empty(method, endpoint, params=None, **kwargs):
        calls.append('empty')
        return {'success': True, 'data': []}

    monkeypatch.setattr('cnstats.common.request_json', fake_empty)
    assert query_tree(pid='p1', dbcode='hgyd') == []
    assert query_tree(pid='p1', dbcode='hgyd') == []
    assert len(calls) == 2

    def fake_nonempty(method, endpoint, params=None, **kwargs):
        calls.append('nonempty')
        return {'success': True, 'data': [{'_id': 'ok', 'name': 'ok', 'isLeaf': True}]}

    monkeypatch.setattr('cnstats.common.request_json', fake_nonempty)
    assert query_tree(pid='p1', dbcode='hgyd')[0]['_id'] == 'ok'
    assert query_tree(pid='p1', dbcode='hgyd')[0]['_id'] == 'ok'
    assert len(calls) == 3


def test_clear_tree_cache(monkeypatch):
    monkeypatch.setattr(
        'cnstats.common.request_json',
        lambda *args, **kwargs: {'success': True, 'data': [{'_id': 'x', 'name': 'x', 'isLeaf': True}]},
    )

    query_tree(pid='p1', dbcode='hgyd')
    query_tree(pid='p2', dbcode='fsyd')
    assert (get_cache_dir() / 'tree_1.json').exists()
    assert (get_cache_dir() / 'tree_4.json').exists()

    clear_tree_cache('hgyd')
    assert not (get_cache_dir() / 'tree_1.json').exists()
    assert (get_cache_dir() / 'tree_4.json').exists()

    clear_tree_cache()
    assert not (get_cache_dir() / 'tree_4.json').exists()


def test_zbcode_forwards_use_cache_false(monkeypatch):
    calls = []

    def fake_query_tree(pid='', dbcode='hgyd', **kwargs):
        calls.append((pid, dbcode, kwargs))
        return [{'_id': 'leaf1', 'name': '货币供应量', 'isLeaf': True}]

    monkeypatch.setattr('cnstats.zbcode.query_tree', fake_query_tree)

    get_tree(dbcode='hgyd', depth=1, print_tree=False, use_cache=False)
    search('货币供应量', dbcode='hgyd', use_cache=False)

    assert len(calls) == 2
    assert calls[0][2] == {'use_cache': False}
    assert calls[1][2] == {'use_cache': False}


def test_query_tree_unverified_does_not_poison_verified_cache(monkeypatch):
    calls = []

    def fake_request_json(method, endpoint, params=None, **kwargs):
        calls.append(kwargs.get('verify'))
        tag = 'unverified' if kwargs.get('verify') is False else 'verified'
        return {'success': True, 'data': [{'_id': tag, 'name': tag, 'isLeaf': True}]}

    monkeypatch.setattr('cnstats.common.request_json', fake_request_json)

    assert query_tree(pid='p1', dbcode='hgyd', verify=False)[0]['_id'] == 'unverified'
    assert query_tree(pid='p1', dbcode='hgyd', verify=True)[0]['_id'] == 'verified'
    assert query_tree(pid='p1', dbcode='hgyd', verify=True)[0]['_id'] == 'verified'
    assert calls == [False, True]


def test_query_tree_refresh_empty_invalidates_stale_entry(monkeypatch):
    responses = [
        {'success': True, 'data': [{'_id': 'old', 'name': 'old', 'isLeaf': True}]},
        {'success': True, 'data': []},
        {'success': True, 'data': [{'_id': 'new', 'name': 'new', 'isLeaf': True}]},
    ]
    calls = []

    def fake_request_json(method, endpoint, params=None, **kwargs):
        calls.append(1)
        return responses.pop(0)

    monkeypatch.setattr('cnstats.common.request_json', fake_request_json)

    assert query_tree(pid='p1', dbcode='hgyd')[0]['_id'] == 'old'
    assert query_tree(pid='p1', dbcode='hgyd', use_cache=False) == []
    assert query_tree(pid='p1', dbcode='hgyd')[0]['_id'] == 'new'
    assert len(calls) == 3


def test_query_tree_does_not_reparse_unchanged_cache_file(monkeypatch):
    from cnstats import common

    load_calls = []
    real_json_load = json.load

    def counting_json_load(*args, **kwargs):
        load_calls.append(1)
        return real_json_load(*args, **kwargs)

    monkeypatch.setattr(common.json, 'load', counting_json_load)
    monkeypatch.setattr(
        'cnstats.common.request_json',
        lambda *args, **kwargs: {'success': True, 'data': [{'_id': 'x', 'name': 'x', 'isLeaf': True}]},
    )

    query_tree(pid='p1', dbcode='hgyd')
    # 清空内存缓存，模拟新进程首次加载磁盘缓存
    common._tree_cache_mem.clear()

    query_tree(pid='p1', dbcode='hgyd')
    query_tree(pid='p1', dbcode='hgyd')
    query_tree(pid='p1', dbcode='hgyd')
    assert len(load_calls) == 1


def test_cli_no_cache_flag(monkeypatch):
    tree_calls = []
    search_calls = []

    def fake_get_tree(id=None, dbcode='hgyd', depth=1, print_tree=True, use_cache=True):
        tree_calls.append((id, dbcode, depth, use_cache))
        return []

    def fake_search(keyword, dbcode='hgyd', max_depth=3, print_results=False, use_cache=True):
        search_calls.append((keyword, dbcode, use_cache))
        return []

    monkeypatch.setattr('cnstats.__main__.get_tree', fake_get_tree)
    monkeypatch.setattr('cnstats.__main__.search', fake_search)

    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--tree', '--no-cache'])
    main()
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--search', 'CPI', '--no-cache'])
    main()

    assert tree_calls == [(None, 'hgyd', 1, False)]
    assert search_calls == [('CPI', 'hgyd', False)]
