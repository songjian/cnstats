import pytest

from cnstats import mcp_server
from cnstats.common import CNStatsError


def test_search_catalog_delegates(monkeypatch):
    calls = []

    def fake_search(keyword, dbcode='hgyd', max_depth=3, print_results=False, use_cache=True):
        calls.append((keyword, dbcode, max_depth, print_results, use_cache))
        return [{'cid': 'c1', 'name': '货币供应量', 'path': '宏观月度 / 金融 / 货币供应量', 'dbcode': dbcode}]

    monkeypatch.setattr(mcp_server, '_search', fake_search)
    res = mcp_server.search_catalog('货币供应量', dbcode='hgyd', max_depth=2, use_cache=False)

    assert len(res) == 1
    assert calls == [('货币供应量', 'hgyd', 2, False, False)]


def test_get_tree_depth_zero_maps_to_none(monkeypatch):
    seen = []

    def fake_get_tree(id=None, dbcode='hgyd', depth=1, print_tree=True, use_cache=True):
        seen.append((id, dbcode, depth, print_tree, use_cache))
        return [{'id': 'n1', 'name': '金融', 'is_leaf': False, 'pid': 'root', 'level': 1}]

    monkeypatch.setattr(mcp_server, '_get_tree', fake_get_tree)
    res = mcp_server.get_tree(pid='p1', dbcode='hgyd', depth=0, use_cache=True)

    assert len(res) == 1
    assert seen == [('p1', 'hgyd', None, False, True)]


def test_get_indicators_and_list_regions(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        '_get_indicators',
        lambda cid, name='', print_list=False: [{'id': 'i1', 'name': 'CPI', 'unit': '%'}],
    )
    assert mcp_server.get_indicators('c1', name='CPI') == [{'id': 'i1', 'name': 'CPI', 'unit': '%'}]
    assert [r['code'] for r in mcp_server.list_regions('gatnd')] == ['710000', '810000', '820000']


def test_query_stats_returns_structured_dicts(monkeypatch):
    monkeypatch.setattr(
        mcp_server,
        '_stats',
        lambda *args, **kwargs: [['CPI', 'id1', '202601', '100.2']],
    )
    assert mcp_server.query_stats('0' * 32, '202601') == [
        {'指标名称': 'CPI', '指标代码': 'id1', '查询日期': '202601', '数值': '100.2'}
    ]

    monkeypatch.setattr(
        mcp_server,
        '_stats',
        lambda *args, **kwargs: [['CPI', 'id1', '北京市', '110000', '202601', '100.1']],
    )
    assert mcp_server.query_stats('0' * 32, '202601', regcode='北京', dbcode='fsyd') == [
        {
            '指标名称': 'CPI',
            '指标代码': 'id1',
            '地区名称': '北京市',
            '地区代码': '110000',
            '查询日期': '202601',
            '数值': '100.1',
        }
    ]

    monkeypatch.setattr(mcp_server, '_stats', lambda *args, **kwargs: [])
    assert mcp_server.query_stats('0' * 32, '202601') == []


def test_create_server_registers_five_tools(monkeypatch):
    class FakeFastMCP:
        def __init__(self, name, instructions=''):
            self.name = name
            self.instructions = instructions
            self.tools = []

        def tool(self):
            def decorator(fn):
                self.tools.append(fn.__name__)
                return fn

            return decorator

    monkeypatch.setattr(mcp_server, '_load_fastmcp', lambda: FakeFastMCP)
    server = mcp_server.create_server()

    assert server.name == 'cn-stats'
    assert server.tools == [
        'search_catalog',
        'get_tree',
        'get_indicators',
        'list_regions',
        'query_stats',
    ]


def test_main_missing_mcp_dependency_exits_cleanly(monkeypatch, capsys):
    def fake_load():
        raise CNStatsError('未安装 MCP 依赖，请先执行: pip install "cn-stats[mcp]"')

    monkeypatch.setattr(mcp_server, '_load_fastmcp', fake_load)
    with pytest.raises(SystemExit) as exc_info:
        mcp_server.main()

    assert exc_info.value.code == 1
    assert 'cn-stats[mcp]' in capsys.readouterr().err
