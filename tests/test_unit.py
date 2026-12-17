import sys
import pytest
import requests

from cnstats import CNStatsError, easyquery, normalize_dates, normalize_regcode
from cnstats.__main__ import _resolve_dbcode, main
from cnstats.common import request_json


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
    def fake_request(self, **kwargs):
        raise requests.Timeout('timed out')

    monkeypatch.setattr(requests.Session, 'request', fake_request)

    with pytest.raises(CNStatsError, match='请求国家统计局接口失败'):
        request_json('GET', 'new/queryIndexTreeAsync', timeout=1)


def test_cli_handles_cnstats_error_gracefully(monkeypatch, capsys):
    def fake_stats(*args, **kwargs):
        raise CNStatsError('模拟错误')

    monkeypatch.setattr('cnstats.__main__.stats', fake_stats)
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '0' * 32, '202601'])

    with pytest.raises(SystemExit) as exc_info:
        main()

    assert exc_info.value.code == 1
    assert '模拟错误' in capsys.readouterr().err
