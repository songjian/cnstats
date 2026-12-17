import sys
import pytest
import requests

from cnstats import CNStatsError, easyquery, get_reg
from cnstats.__main__ import _resolve_dbcode, main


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
    assert _resolve_dbcode(None, '370200') == 'csyd'
    # 显式传入 --dbcode 时不应被 --regcode 覆盖
    assert _resolve_dbcode('fsnd', '110000') == 'fsnd'
    assert _resolve_dbcode('fsjd', '110000') == 'fsjd'
    assert _resolve_dbcode('csnd', '370200') == 'csnd'


def test_cli_keeps_explicit_dbcode_with_regcode(monkeypatch, capsys):
    captured_call = {}

    def fake_stats(zbcode, datestr, regcode=None, dbcode='hgyd', as_df=False, h=None):
        captured_call['args'] = (zbcode, datestr, regcode, dbcode)
        return [['生产总值', 'A010101', '北京市', '110000', '2023', '43760.7']]

    monkeypatch.setattr('cnstats.__main__.stats', fake_stats)
    monkeypatch.setattr(
        sys,
        'argv',
        ['cn-stats', 'A010101', '2023', '--regcode', '110000', '--dbcode', 'fsnd'],
    )

    main()

    assert captured_call['args'] == ('A010101', '2023', '110000', 'fsnd')
    out = capsys.readouterr().out
    assert '北京市' in out
    assert '43760.7' in out


def test_easyquery_403_raises_clear_error(monkeypatch):
    def fake_post(self, url, **kwargs):
        return DummyResponse(
            status_code=403,
            text='<html><title>403 Forbidden</title>reason:UrlACL</html>',
            headers={'Content-Type': 'text/html; charset=utf-8'},
        )

    monkeypatch.setattr(requests.Session, 'post', fake_post)

    with pytest.raises(CNStatsError, match='HTTP 403'):
        easyquery(dbcode='hgyd')


def test_easyquery_non_json_raises_clear_error(monkeypatch):
    def fake_post(self, url, **kwargs):
        return DummyResponse(
            status_code=200,
            text='<html>maintenance</html>',
            json_data=None,
            headers={'Content-Type': 'text/html'},
        )

    monkeypatch.setattr(requests.Session, 'post', fake_post)

    with pytest.raises(CNStatsError, match='非 JSON'):
        easyquery(dbcode='hgyd')


def test_easyquery_network_exception_wrapped(monkeypatch):
    def fake_post(self, url, **kwargs):
        raise requests.Timeout('timed out')

    monkeypatch.setattr(requests.Session, 'post', fake_post)

    with pytest.raises(CNStatsError, match='请求国家统计局接口失败'):
        easyquery(dbcode='hgyd', timeout=1)


def test_easyquery_h_parameter_and_default_args(monkeypatch):
    calls = []

    def fake_post(self, url, data=None, **kwargs):
        calls.append((url, data, kwargs.get('timeout')))
        return DummyResponse(status_code=200, json_data={'returncode': 200})

    monkeypatch.setattr(requests.Session, 'post', fake_post)

    res = easyquery(dbcode='hgyd', h=1, timeout=5)
    assert res == {'returncode': 200}
    assert calls[0][0] == 'https://data.stats.gov.cn/easyquery.htm?h=1'
    assert calls[0][1]['wds'] == '[]'
    assert calls[0][1]['dfwds'] == '[]'
    assert calls[0][2] == 5


def test_get_reg_handles_non_200_and_any_wdnode_order(monkeypatch):
    monkeypatch.setattr('cnstats.regcode.easyquery', lambda **kwargs: {'returncode': 500})
    assert get_reg() == []

    monkeypatch.setattr(
        'cnstats.regcode.easyquery',
        lambda **kwargs: {
            'returncode': 200,
            'returndata': {
                'wdnodes': [
                    {'wdcode': 'reg', 'nodes': [{'code': '110000', 'name': '北京市'}]},
                    {'wdcode': 'zb', 'nodes': []},
                ]
            },
        },
    )
    assert get_reg() == [{'code': '110000', 'name': '北京市'}]


def test_cli_handles_cnstats_error_gracefully(monkeypatch, capsys):
    def fake_stats(*args, **kwargs):
        raise CNStatsError('请求被国家统计局服务器拒绝 (HTTP 403)')

    monkeypatch.setattr('cnstats.__main__.stats', fake_stats)
    monkeypatch.setattr(sys, 'argv', ['cn-stats', 'A0D01', '202201'])

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    err = capsys.readouterr().err
    assert 'HTTP 403' in err
