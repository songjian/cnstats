import sys

import pytest

from cnstats.__main__ import main

M2_CID = '82130c6621a745cda3d64b090e733383'
CPI_PROV_CID = 'b5e122302ad745358ba7415bd4a22c2f'
CPI_PROV_IND = '02d75ee002764e2ea53f263e52109e8f'
CPI_NATIONAL_CID = '5c7452825c7c4dcba391db5ca7f335c5'


@pytest.mark.vcr
def test_cli_simple_query(capsys, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['cn-stats', M2_CID, '202601'])
    main()
    out = capsys.readouterr().out
    assert '+---' in out
    assert '货币' in out
    assert '202601' in out


@pytest.mark.vcr
def test_cli_reg_query(capsys, monkeypatch):
    monkeypatch.setattr(
        sys,
        'argv',
        ['cn-stats', CPI_PROV_CID, '202601', '--regcode', '110000', '--indicator', CPI_PROV_IND],
    )
    main()
    out = capsys.readouterr().out
    assert '+---' in out
    assert '北京市' in out
    assert '地区名称' in out
    assert '地区代码' in out


def test_cli_tree_query(capsys, monkeypatch):
    monkeypatch.setattr(
        'cnstats.zbcode.query_tree',
        lambda pid='', dbcode='hgyd': [
            {'_id': '3c9c459384c74f578f3541b2198aac70', 'name': '价格指数', 'isLeaf': False},
            {'_id': '4fb2f4d836a24c1a824a26e2b04b7009', 'name': '金融', 'isLeaf': False},
        ],
    )
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--tree'])
    main()
    out = capsys.readouterr().out
    assert '+---' not in out
    assert '价格指数' in out
    assert '[目录]' in out


def test_cli_indicators_query(capsys, monkeypatch):
    monkeypatch.setattr(
        'cnstats.zbcode.query_indicators',
        lambda cid, name='': [
            {
                '_id': '53180dfb9c14411ba4b762307c85920c',
                'i_showname': '居民消费价格指数 (上年同月=100)',
                'du_name': '%',
                'catalogid': cid,
            }
        ],
    )
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--indicators', CPI_NATIONAL_CID])
    main()
    out = capsys.readouterr().out
    assert '+---' in out
    assert '居民消费价格指数' in out
    assert '53180dfb9c14411ba4b762307c85920c' in out


def test_cli_list_regcode(capsys, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['cn-stats', '--list-regcode'])
    main()
    out = capsys.readouterr().out
    assert '110000 北京市' in out
    assert '310000 上海市' in out
