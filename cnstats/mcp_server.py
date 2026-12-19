import sys
from typing import Any

from .common import CNStatsError
from .regcode import get_reg
from .stats import stats as _stats
from .zbcode import get_indicators as _get_indicators
from .zbcode import get_tree as _get_tree
from .zbcode import search as _search

_NATIONAL_HEADERS = ('指标名称', '指标代码', '查询日期', '数值')
_REGIONAL_HEADERS = ('指标名称', '指标代码', '地区名称', '地区代码', '查询日期', '数值')


def search_catalog(
    keyword: str,
    dbcode: str = 'hgyd',
    max_depth: int = 3,
    use_cache: bool = True,
) -> list[dict[str, Any]]:
    """按关键词搜索国家统计局指标目录，返回可直接查询的叶子目录 cid 列表。"""
    return _search(
        keyword,
        dbcode=dbcode,
        max_depth=max_depth,
        print_results=False,
        use_cache=use_cache,
    )


def get_tree(
    pid: str | None = None,
    dbcode: str = 'hgyd',
    depth: int = 1,
    use_cache: bool = True,
) -> list[dict[str, Any]]:
    """浏览国家统计局指标目录树（depth=0 表示展开全部）。"""
    effective_depth = None if depth <= 0 else depth
    return _get_tree(
        id=pid,
        dbcode=dbcode,
        depth=effective_depth,
        print_tree=False,
        use_cache=use_cache,
    )


def get_indicators(cid: str, name: str = '') -> list[dict[str, Any]]:
    """列出指定叶子目录 cid 下的指标 UUID、名称和单位。"""
    return _get_indicators(cid, name=name, print_list=False)


def list_regions(dbcode: str = 'fsyd') -> list[dict[str, Any]]:
    """列出分省（fs*）、主要城市（cs*）或港澳台（gat*）的地区代码与名称。"""
    return get_reg(dbcode)


def query_stats(
    cid: str,
    datestr: str | None = None,
    regcode: str | list[str] | None = None,
    dbcode: str = 'hgyd',
    indicator_ids: str | list[str] | None = None,
) -> list[dict[str, str]]:
    """查询国家统计局统计数据，返回结构化记录列表。

    - cid: 叶子目录 32 位 UUID（先通过 search_catalog 或 get_tree 获取）。
    - datestr: 如 '202601'、'202601,202606'、'202601-202606'、'2025Q1-2025Q4'、'2024'；留空查最近若干期。
    - regcode: 可选地区代码或名称；支持多个（如 '北京,上海' 或 ['北京', '上海']）或 'all'（仅分省/城市/港澳台库）。
    - dbcode: 数据库代码，默认 'hgyd'（可选 hgyd/hgjd/hgnd/fsyd/fsjd/fsnd/csyd/csnd/gatyd/gatnd 或 1..10）。
    - indicator_ids: 可选单个指标 UUID、逗号分隔字符串或列表，仅返回指定指标。
    """
    rows = _stats(
        cid,
        datestr=datestr,
        regcode=regcode,
        dbcode=dbcode,
        indicator_ids=indicator_ids,
    )
    if not rows:
        return []
    headers = _REGIONAL_HEADERS if len(rows[0]) == 6 else _NATIONAL_HEADERS
    return [dict(zip(headers, row)) for row in rows]


def _load_fastmcp():
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise CNStatsError(
            '未安装 MCP 依赖，请先执行: pip install "cn-stats[mcp]" 或 uvx --from "cn-stats[mcp]" cnstats-mcp'
        ) from exc
    return FastMCP


def create_server():
    """创建并注册 cn-stats 的只读 MCP Server 实例。"""
    FastMCP = _load_fastmcp()
    server = FastMCP(
        name='cn-stats',
        instructions=(
            '查询中国国家统计局新版公开数据（32 位 UUID 目录/指标体系）。'
            '请先用 search_catalog 或 get_tree 获取叶子目录 cid，'
            '必要时用 get_indicators 获取指标 UUID、用 list_regions 查看地区代码，再调用 query_stats。'
        ),
    )
    server.tool()(search_catalog)
    server.tool()(get_tree)
    server.tool()(get_indicators)
    server.tool()(list_regions)
    server.tool()(query_stats)
    return server


def main() -> None:
    try:
        server = create_server()
    except CNStatsError as exc:
        print(f'错误: {exc}', file=sys.stderr)
        sys.exit(1)
    server.run()


if __name__ == '__main__':
    main()
