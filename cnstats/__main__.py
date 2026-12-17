import argparse
import sys
from tabulate import tabulate

from .common import CNStatsError
from .regcode import get_reg
from .stats import stats
from .zbcode import get_tree


def _resolve_dbcode(dbcode, regcode):
    if dbcode is not None:
        return dbcode
    if regcode:
        if regcode[-4:] == '0000':
            return 'fsyd'
        return 'csyd'
    return 'hgyd'


def main():
    parser = argparse.ArgumentParser(prog='cn-stats', description='获取中国国家统计局网站数据Python包')
    parser.add_argument('--tree', action='store_true', help='列出指标代码，支持在后面添加 [zbcode] 来查看子指标')
    parser.add_argument('--list-regcode', action='store_true', help='列出地区代码, 默认列出分省地区代码，列出主要城市代码添加 --dbcode csnd 参数')
    parser.add_argument(
        '--dbcode',
        nargs='?',
        const='hgyd',
        default=None,
        help='数据库代码, 默认: hgyd(宏观月度), 可选: hgjd(宏观季度), hgnd(宏观年度), fsyd(分省月度), fsjd(分省季度), fsnd(分省年度), csyd(城市月度), csjd(城市季度), csnd(城市年度)',
    )
    parser.add_argument('--regcode', nargs='?', help='地区代码, 例如: 110000 是北京市')
    parser.add_argument('zbcode', help='指标代码', nargs='?')
    parser.add_argument('date', help='查询日期', nargs='?')
    args = parser.parse_args()

    try:
        if args.tree:
            root = args.zbcode if args.zbcode else 'zb'
            get_tree(root, args.dbcode or 'hgyd')
        elif args.list_regcode:
            if args.dbcode and args.dbcode[:2] == 'cs':
                for n in get_reg('csnd'):
                    print(n['code'], n['name'])
            else:
                for n in get_reg():
                    print(n['code'], n['name'])
        else:
            dbcode = _resolve_dbcode(args.dbcode, args.regcode)
            r = stats(args.zbcode, args.date, args.regcode, dbcode)
            if r and len(r[0]) == 6:
                headers = ["指标名称", "指标代码", "地区名称", "地区代码", "查询日期", "数值"]
            else:
                headers = ["指标名称", "指标代码", "查询日期", "数值"]
            print(tabulate(r, headers=headers, tablefmt="pretty"))
    except CNStatsError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
