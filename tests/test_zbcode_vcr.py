from cnstats.zbcode import get_indicators, get_tree, search


def test_get_tree(capsys, monkeypatch):
    monkeypatch.setattr(
        'cnstats.zbcode.query_tree',
        lambda pid='', dbcode='hgyd': [
            {'_id': '3c9c459384c74f578f3541b2198aac70', 'name': '价格指数', 'isLeaf': False},
            {'_id': '4fb2f4d836a24c1a824a26e2b04b7009', 'name': '金融', 'isLeaf': False},
        ],
    )
    nodes = get_tree(dbcode='hgyd', depth=1)
    captured = capsys.readouterr()
    assert isinstance(nodes, list)
    assert len(nodes) == 2
    assert any(n['name'] == '价格指数' for n in nodes)
    assert '价格指数' in captured.out


def test_get_indicators(monkeypatch):
    monkeypatch.setattr(
        'cnstats.zbcode.query_indicators',
        lambda cid, name='': [
            {
                '_id': '53180dfb9c14411ba4b762307c85920c',
                'i_showname': '居民消费价格指数 (上年同月=100) ',
                'du_name': '%',
                'catalogid': cid,
                'daterange_sdate': '2026-01-01 00:00:00',
            }
        ],
    )
    inds = get_indicators('5c7452825c7c4dcba391db5ca7f335c5')
    assert isinstance(inds, list)
    assert len(inds) == 1
    assert inds[0]['id'] == '53180dfb9c14411ba4b762307c85920c'
    assert inds[0]['name'] == '居民消费价格指数 (上年同月=100)'
    assert inds[0]['unit'] == '%'


def test_search_catalog(monkeypatch):
    tree_map = {
        'fc982599aa684be7969d7b90b1bd0e84': [
            {'_id': '4fb2f4d836a24c1a824a26e2b04b7009', 'name': '金融', 'isLeaf': False},
        ],
        '4fb2f4d836a24c1a824a26e2b04b7009': [
            {'_id': '82130c6621a745cda3d64b090e733383', 'name': '货币供应量', 'isLeaf': True},
        ],
    }
    monkeypatch.setattr('cnstats.zbcode.query_tree', lambda pid='', dbcode='hgyd': tree_map.get(pid, []))
    results = search('货币供应量', dbcode='hgyd')
    assert results == [
        {
            'cid': '82130c6621a745cda3d64b090e733383',
            'name': '货币供应量',
            'path': '宏观月度 / 金融 / 货币供应量',
            'dbcode': 'hgyd',
        }
    ]
