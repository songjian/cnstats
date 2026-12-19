import argparse
import sys
from tabulate import tabulate

from .common import CNStatsError
from .regcode import get_reg, is_province_code, normalize_regcode
from .stats import stats
from .zbcode import get_indicators, get_tree, search


def _resolve_dbcode(dbcode, regcode):
    if dbcode is not None:
        return dbcode
    if regcode:
        full_code, _ = normalize_regcode(regcode)
        if is_province_code(full_code):
            return 'fsyd'
        return 'csyd'
    return 'hgyd'


def main():
    parser = argparse.ArgumentParser(prog='cn-stats', description='获取中国国家统计局网站数据Python包')
    parser.add_argument('--tree', action='store_true', help='列出指标目录树，支持在后面添加 [cid] 查看下级目录')
    parser.add_argument('--depth', type=int, default=1, help='配合 --tree 使用，展开层级（默认 1，设为 0 表示展开全部）')
    parser.add_argument('--no-cache', action='store_true', help='不使用本地目录树缓存，强制从接口重新拉取')
    parser.add_argument('--search', metavar='KEYWORD', help='按关键词搜索指标目录并返回可查询的目录 ID')
    parser.add_argument('--indicators', metavar='CID', help='列出指定叶子目录 ID 下的所有指标 UUID')
    parser.add_argument('--indicator', metavar='ID', help='仅查询指定指标 UUID（多个用英文逗号分隔）')
    parser.add_argument('--list-regcode', action='store_true', help='列出地区代码，默认分省，列出主要城市请加 --dbcode csnd')
    parser.add_argument(
        '--dbcode',
        nargs='?',
        const='hgyd',
        default=None,
        help='数据库代码，默认: hgyd(宏观月度)，可选: hgjd(宏观季度), hgnd(宏观年度), fsyd(分省月度), fsjd(分省季度), fsnd(分省年度), csyd(城市月度), csnd(城市年度), gatyd(港澳台月度), gatnd(港澳台年度)',
    )
    parser.add_argument('--regcode', nargs='?', help='地区代码或名称，例如: 110000、110000000000 或 北京')
    parser.add_argument('zbcode', help='叶子目录 ID (cid)，可通过 --tree 或 --search 获取', nargs='?')
    parser.add_argument('date', help='查询日期，如 202601、202601,202603、202601-202606、2026（留空查最近若干期）', nargs='?')
    args = parser.parse_args()

    try:
        if args.tree:
            depth = None if args.depth <= 0 else args.depth
            get_tree(args.zbcode, dbcode=args.dbcode or 'hgyd', depth=depth, use_cache=not args.no_cache)
        elif args.search:
            results = search(
                args.search,
                dbcode=args.dbcode or 'hgyd',
                print_results=False,
                use_cache=not args.no_cache,
            )
            if not results:
                print('未找到匹配的目录。')
            else:
                rows = [[r['cid'], r['path']] for r in results]
                print(tabulate(rows, headers=['目录 ID (cid)', '目录路径'], tablefmt='pretty'))
        elif args.indicators:
            items = get_indicators(args.indicators, name=args.zbcode or '', print_list=False)
            if not items:
                print('未找到指标。')
            else:
                rows = [[i['id'], i['name'], i['unit']] for i in items]
                print(tabulate(rows, headers=['指标 UUID', '指标名称', '单位'], tablefmt='pretty'))
        elif args.list_regcode:
            for n in get_reg(args.dbcode or 'fsyd'):
                print(n['code'], n['name'])
        else:
            dbcode = _resolve_dbcode(args.dbcode, args.regcode)
            r = stats(
                args.zbcode,
                args.date,
                regcode=args.regcode,
                dbcode=dbcode,
                indicator_ids=args.indicator,
            )
            if r and len(r[0]) == 6:
                headers = ['指标名称', '指标代码', '地区名称', '地区代码', '查询日期', '数值']
            else:
                headers = ['指标名称', '指标代码', '查询日期', '数值']
            print(tabulate(r, headers=headers, tablefmt='pretty'))
    except CNStatsError as exc:
        print(f'错误: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
