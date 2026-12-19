import json
import sys
from pathlib import Path

import pytest
import requests

from cnstats import CNStatsError, easyquery, get_reg, normalize_dates, normalize_regcode, stats
from cnstats.__main__ import _resolve_dbcode, main
from cnstats.common import query_tree, request_json


class DummyResponse:
    def __init__(self, status_code=200, text='', json_data=None, headers=None):
        self.status_code = status_code
        self.text = text
        self._json_data = json_data
        self.headers = headers or {'Content-Type': 'application/json'}

    @property
    def ok(self):
        return 200 <= self.status_code < 400

    def json(self):
        if self._json_data is None:
            raise ValueError('Expecting value: line 1 column 1 (char 0)')
        return self._json_data


def test_resolve_dbcode_respects_explicit_dbcode():
    assert _resolve_dbcode(None, None) == 'hgyd'
    assert _resolve_dbcode(None, '110000') == 'fsyd'
    assert _resolve_dbcode(None, '北京') == 'fsyd'
    assert _resolve_dbcode(None, '370200') == 'csyd'
    assert _resolve_dbcode(None, '青岛') == 'csyd'
    # 显式传入 --dbcode 时不应被 --regcode 覆盖
    assert _resolve_dbcode('fsnd', '110000') == 'fsnd'
    assert _resolve_dbcode('fsjd', '110000') == 'fsjd'
    assert _resolve_dbcode('csnd', '370200') == 'csnd'


def test_normalize_dates_formats():
    assert normalize_dates(None, 'M') == []
    assert normalize_dates('202601', 'M') == ['202601MM']
    assert normalize_dates('202601,202606', 'M') == ['202601MM', '202606MM']
    assert normalize_dates('202601-202606', 'M') == ['202601MM-202606MM']
    assert normalize_dates('2026', 'M') == ['202601MM-202612MM']
    assert normalize_dates('2025Q1', 'Q') == ['202501SS']
    assert normalize_dates('2025A,2025D', 'Q') == ['202501SS', '202504SS']
    assert normalize_dates('2025', 'Q') == ['202501SS-202504SS']
    assert normalize_dates('2024', 'Y') == ['2024YY']
    assert normalize_dates('2020-2024', 'Y') == ['2020YY-2024YY']
    with pytest.raises(CNStatsError):
        normalize_dates('invalid', 'M')


def test_normalize_regcode_invalid():
    with pytest.raises(CNStatsError):
        normalize_regcode('不存在的城市')
    with pytest.raises(CNStatsError):
        normalize_regcode('12345')


def test_easyquery_deprecated_error():
    with pytest.raises(CNStatsError, match='停用旧版 easyquery.htm'):
        easyquery()


def test_cli_keeps_explicit_dbcode_with_regcode(monkeypatch, capsys):
    captured_call = {}

    def fake_stats(zbcode, datestr, regcode=None, dbcode='hgyd', as_df=False, indicator_ids=None, h=None):
        captured_call['args'] = (zbcode, datestr, regcode, dbcode, indicator_ids)
        return [['生产总值', 'id1', '北京市', '110000', '2023', '43760.7']]

    monkeypatch.setattr('cnstats.__main__.stats', fake_stats)
    monkeypatch.setattr(
        sys,
        'argv',
        ['cn-stats', '0' * 32, '2023', '--regcode', '110000', '--dbcode', 'fsnd'],
    )

    main()

    assert captured_call['args'] == ('0' * 32, '2023', '110000', 'fsnd', None)
    out = capsys.readouterr().out
    assert '北京市' in out
    assert '43760.7' in out


def test_request_json_403_raises_clear_error(monkeypatch):
    def fake_request(self, **kwargs):
        return DummyResponse(
            status_code=403,
            text='<html><title>403 Forbidden</title></html>',
            headers={'Content-Type': 'text/html; charset=utf-8'},
        )

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='HTTP 403'):
        request_json('GET', 'new/queryIndexTreeAsync')


def test_request_json_js_challenge_raises_clear_error(monkeypatch):
    def fake_request(self, **kwargs):
        return DummyResponse(
            status_code=200,
            text='<!DOCTYPE HTML><html><body><noscript><h1>Please enable JavaScript and refresh the page.</h1></noscript></body></html>',
            json_data=None,
            headers={'Content-Type': 'text/html'},
        )

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='安全验证/频率限制'):
        request_json('GET', 'new/queryIndexTreeAsync')


def test_request_json_non_json_raises_clear_error(monkeypatch):
    def fake_request(self, **kwargs):
        return DummyResponse(
            status_code=200,
            text='<html>error page</html>',
            json_data=None,
            headers={'Content-Type': 'text/html'},
        )

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='非 JSON'):
        request_json('GET', 'new/queryIndicatorsByCid')


def test_request_json_api_failure_raises_clear_error(monkeypatch):
    def fake_request(self, **kwargs):
        return DummyResponse(
            status_code=200,
            json_data={'success': False, 'message': '参数错误'},
        )

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='参数错误'):
        request_json('POST', 'stream/esData')


def test_request_json_network_exception_wrapped(monkeypatch):
    monkeypatch.setattr('cnstats.common.time.sleep', lambda *_: None)

    def fake_request(self, **kwargs):
        raise requests.Timeout('timed out')

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='请求国家统计局接口失败'):
        request_json('GET', 'new/queryIndexTreeAsync', timeout=1)


def test_request_json_retries_transient_errors_and_succeeds(monkeypatch):
    sleeps = []
    attempts = []
    responses = [
        requests.Timeout('temporary timeout'),
        DummyResponse(status_code=503, text='Service Unavailable'),
        DummyResponse(status_code=200, json_data={'success': True, 'data': ['ok']}),
    ]

    monkeypatch.setattr('cnstats.common.time.sleep', lambda s: sleeps.append(s))

    def fake_request(self, **kwargs):
        attempts.append(1)
        resp = responses.pop(0)
        if isinstance(resp, Exception):
            raise resp
        return resp

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    payload = request_json('GET', 'new/queryIndexTreeAsync', retries=2, backoff=0.5)
    assert payload == {'success': True, 'data': ['ok']}
    assert len(attempts) == 3
    assert sleeps == [0.5, 1.0]


def test_request_json_does_not_retry_403(monkeypatch):
    attempts = []

    def fake_request(self, **kwargs):
        attempts.append(1)
        return DummyResponse(status_code=403, text='Forbidden')

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='HTTP 403'):
        request_json('GET', 'new/queryIndexTreeAsync', retries=2)
    assert len(attempts) == 1


def test_request_json_honors_retry_after_and_skips_long_cooldown(monkeypatch):
    sleeps = []
    monkeypatch.setattr('cnstats.common.time.sleep', lambda s: sleeps.append(s))

    # Retry-After 在上限内时按其等待后重试成功
    responses = [
        DummyResponse(status_code=429, text='Too Many Requests', headers={'Retry-After': '2'}),
        DummyResponse(status_code=200, json_data={'success': True, 'data': ['ok']}),
    ]
    monkeypatch.setattr(requests.Session, 'request', lambda self, **kwargs: responses.pop(0))
    assert request_json('GET', 'new/queryIndexTreeAsync', retries=2, backoff=0.5)['data'] == ['ok']
    assert sleeps == [2.0]

    # Retry-After 过长时不再盲目重试
    attempts = []
    monkeypatch.setattr(
        requests.Session,
        'request',
        lambda self, **kwargs: (attempts.append(1) or DummyResponse(status_code=429, text='Rate limit', headers={'Retry-After': '60'})),
    )
    with pytest.raises(CNStatsError, match='HTTP 429'):
        request_json('GET', 'new/queryIndexTreeAsync', retries=2, backoff=0.5)
    assert len(attempts) == 1


def test_request_json_does_not_retry_ssl_or_redirect_errors(monkeypatch):
    for exc in (requests.exceptions.SSLError('bad cert'), requests.TooManyRedirects('loop')):
        attempts = []

        def fake_request(self, _exc=exc, _attempts=attempts, **kwargs):
            _attempts.append(1)
            raise _exc

        monkeypatch.setattr(requests.Session, 'request', fake_request)
        with pytest.raises(CNStatsError, match='请求国家统计局接口失败'):
            request_json('GET', 'new/queryIndexTreeAsync', retries=2)
        assert len(attempts) == 1


def test_cli_handles_cnstats_error_gracefully(monkeypatch, capsys):
    def fake_stats(*args, **kwargs):
        raise CNStatsError('模拟错误')

    monkeypatch.setattr('cnstats.__main__.stats', fake_stats)
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '0' * 32, '202601'])

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    assert '模拟错误' in capsys.readouterr().err


def test_get_reg_gat_and_normalize_gat():
    for db in ('gatyd', 'gatnd', '9', '10'):
        regs = get_reg(db)
        assert [r['code'] for r in regs] == ['710000', '810000', '820000']
    assert normalize_regcode('香港') == ('810000000000', '中国香港')
    assert normalize_regcode('中国香港') == ('810000000000', '中国香港')
    assert normalize_regcode('澳门特别行政区') == ('820000000000', '中国澳门')
    assert normalize_regcode('台湾省') == ('710000000000', '中国台湾')
    assert _resolve_dbcode(None, '香港') == 'gatyd'
    assert _resolve_dbcode(None, 'all') == 'fsyd'
    assert _resolve_dbcode(None, '北京,上海') == 'fsyd'


def test_normalize_regcode_rejects_bare_suffix():
    with pytest.raises(CNStatsError):
        normalize_regcode('省')
    with pytest.raises(CNStatsError):
        normalize_regcode('市')


def test_stats_multi_region_and_all(monkeypatch):
    import importlib

    stats_mod = importlib.import_module('cnstats.stats')
    calls = []

    def fake_query_es_data(cid, indicator_ids=None, dts=None, das=None, dbcode='hgyd', show_type='1', **kwargs):
        calls.append({'das': das, 'dts': dts, 'show_type': show_type})
        if show_type == '2':
            return [
                {
                    'code': d['value'],
                    'name': d['text'],
                    'values': [
                        {'i_showname': 'CPI', '_id': 'id1', 'dt': dts[0], 'value': 100.1}
                    ],
                }
                for d in das
            ]
        return [
            {
                'code': '202601MM',
                'values': [
                    {'i_showname': 'CPI', '_id': 'id1', 'da': das[0]['value'], 'value': 100.1}
                ],
            }
        ]

    monkeypatch.setattr(stats_mod, 'query_es_data', fake_query_es_data)

    rows = stats('0' * 32, '202601', regcode='北京,上海,北京', dbcode='fsyd')
    assert calls[-1]['show_type'] == '2'
    assert [d['value'] for d in calls[-1]['das']] == ['110000000000', '310000000000']
    assert [r[2] for r in rows] == ['北京', '上海']
    assert [r[3] for r in rows] == ['110000', '310000']

    rows_list = stats('0' * 32, '202601', regcode=['青岛', '济南'], dbcode='csyd')
    assert calls[-1]['show_type'] == '2'
    assert [r[2] for r in rows_list] == ['青岛', '济南']

    rows_all = stats('0' * 32, '2023', regcode='all', dbcode='gatnd')
    assert calls[-1]['show_type'] == '2'
    assert len(calls[-1]['das']) == 3
    assert len(rows_all) == 3

    calls.clear()
    rows_range = stats('0' * 32, '202601-202602', regcode=['北京', '上海'], dbcode='fsyd')
    assert len(calls) == 2
    assert all(c['show_type'] == '1' for c in calls)
    assert [r[2] for r in rows_range] == ['北京', '上海']


def test_query_tree_without_home_directory(monkeypatch):
    monkeypatch.delenv('XDG_CACHE_HOME', raising=False)
    monkeypatch.setattr(Path, 'home', classmethod(lambda cls: (_ for _ in ()).throw(RuntimeError('no home'))))
    monkeypatch.setattr(
        'cnstats.common.request_json',
        lambda *args, **kwargs: {'success': True, 'data': [{'_id': 'n1', 'name': '节点', 'isLeaf': True}]},
    )

    assert query_tree(pid='p1', dbcode='hgyd') == [{'_id': 'n1', 'name': '节点', 'isLeaf': True}]


def test_cli_format_csv_json_and_output_file(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(
        'cnstats.__main__.stats',
        lambda *args, **kwargs: [['CPI', 'id1', '北京市', '110000', '202601', '100.1']],
    )

    monkeypatch.setattr(sys, 'argv', ['cn-stats', '0' * 32, '202601', '--format', 'csv'])
    main()
    csv_out = capsys.readouterr().out.strip().splitlines()
    assert csv_out[0] == '指标名称,指标代码,地区名称,地区代码,查询日期,数值'
    assert csv_out[1] == 'CPI,id1,北京市,110000,202601,100.1'

    out_file = tmp_path / 'sub' / 'out.json'
    monkeypatch.setattr(
        sys,
        'argv',
        ['cn-stats', '0' * 32, '202601', '--format', 'json', '-o', str(out_file)],
    )
    main()
    captured = capsys.readouterr()
    assert captured.out == ''
    assert str(out_file) in captured.err
    parsed = json.loads(out_file.read_text(encoding='utf-8'))
    assert parsed == [
        {
            '指标名称': 'CPI',
            '指标代码': 'id1',
            '地区名称': '北京市',
            '地区代码': '110000',
            '查询日期': '202601',
            '数值': '100.1',
        }
    ]


def test_resolve_dbcode_all_regions_and_conflict():
    assert _resolve_dbcode(None, '北京,青岛') == 'csyd'
    assert _resolve_dbcode(None, '青岛,北京') == 'csyd'
    assert _resolve_dbcode(None, '北京,上海') == 'fsyd'
    assert _resolve_dbcode(None, '全国') == 'hgyd'
    assert _resolve_dbcode(None, '全国,北京') == 'fsyd'
    with pytest.raises(CNStatsError, match='跨越多个数据库'):
        _resolve_dbcode(None, '香港,青岛')


def test_stats_all_rejected_on_macro_db():
    for db in ('hgyd', 'hgjd', 'hgnd', '1', '2', '3'):
        with pytest.raises(CNStatsError, match='不支持 regcode="all"'):
            stats('0' * 32, None, regcode='all', dbcode=db)


def test_cli_structured_output_for_empty_and_metadata_commands(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr('cnstats.__main__.search', lambda *args, **kwargs: [])
    monkeypatch.setattr('cnstats.__main__.get_indicators', lambda *args, **kwargs: [])
    monkeypatch.setattr(
        'cnstats.__main__.get_tree',
        lambda *args, **kwargs: [{'id': 'n1', 'is_leaf': True, 'name': '节点', 'pid': 'root', 'level': 1}],
    )

    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--search', '无结果', '--format', 'json'])
    main()
    assert json.loads(capsys.readouterr().out) == []

    ind_csv = tmp_path / 'ind.csv'
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--indicators', '0' * 32, '--format', 'csv', '-o', str(ind_csv)])
    main()
    assert ind_csv.read_text(encoding='utf-8').strip() == '指标 UUID,指标名称,单位'
    capsys.readouterr()

    tree_json = tmp_path / 'tree.json'
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--tree', '--format', 'json', '-o', str(tree_json)])
    main()
    assert json.loads(tree_json.read_text(encoding='utf-8'))[0]['目录 ID'] == 'n1'
    capsys.readouterr()

    reg_json = tmp_path / 'reg.json'
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--list-regcode', '--dbcode', 'gatnd', '--format', 'json', '-o', str(reg_json)])
    main()
    assert len(json.loads(reg_json.read_text(encoding='utf-8'))) == 3
    capsys.readouterr()

    monkeypatch.setattr('cnstats.__main__.stats', lambda *args, **kwargs: [])
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '0' * 32, '202601', '--regcode', '北京', '--format', 'csv'])
    main()
    assert capsys.readouterr().out.strip() == '指标名称,指标代码,地区名称,地区代码,查询日期,数值'
