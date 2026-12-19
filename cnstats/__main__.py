import argparse
import csv
import io
import json
import sys
from pathlib import Path

from tabulate import tabulate

from .aliases import list_aliases, resolve_alias
from .common import CNStatsError
from .regcode import get_reg, is_gat_code, is_province_code, normalize_regcode
from .stats import _resolve_das, stats
from .zbcode import get_indicators, get_tree, search


def _resolve_dbcode(dbcode, regcode, zbcode=None):
    if dbcode is not None:
        return dbcode
    alias = resolve_alias(zbcode)
    if alias:
        return alias['dbcode']
    if regcode:
        raw = str(regcode).strip()
        if raw.lower() == 'all':
            return 'fsyd'
        parts = [part.strip() for part in raw.split(',') if part.strip()]
        if not parts:
            return 'hgyd'
        full_codes = {normalize_regcode(part)[0] for part in parts}
        non_national = {code for code in full_codes if code != '000000000000'}
        if not non_national:
            return 'hgyd'

        prov_codes = {r['full_code'] for r in get_reg('fsyd')}
        city_codes = {r['full_code'] for r in get_reg('csyd')}
        gat_codes = {r['full_code'] for r in get_reg('gatyd')}

        if non_national <= prov_codes:
            return 'fsyd'
        if non_national <= city_codes:
            return 'csyd'
        if non_national <= gat_codes:
            return 'gatyd'
        if all(is_province_code(code) for code in non_national):
            return 'fsyd'
        if all(not is_province_code(code) and not is_gat_code(code) for code in non_national):
            return 'csyd'
        raise CNStatsError(
            f'所选地区 "{regcode}" 跨越多个数据库（分省/城市/港澳台），请显式指定 --dbcode。'
        )
    return 'hgyd'


def _format_output(rows, headers, fmt='table'):
    if fmt == 'csv':
        buf = io.StringIO(newline='')
        writer = csv.writer(buf, lineterminator='\n')
        writer.writerow(headers)
        writer.writerows(rows)
        return buf.getvalue().rstrip('\n')
    if fmt == 'json':
        records = [dict(zip(headers, row)) for row in rows]
        return json.dumps(records, ensure_ascii=False, indent=2)
    return tabulate(rows, headers=headers, tablefmt='pretty')


def _emit_output(text, output_path=None):
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + '\n', encoding='utf-8')
        print(f'已写入 {path}', file=sys.stderr)
    else:
        print(text)


def main():
    parser = argparse.ArgumentParser(prog='cn-stats', description='获取中国国家统计局网站数据Python包')
    parser.add_argument('--tree', action='store_true', help='列出指标目录树，支持在后面添加 [cid] 查看下级目录')
    parser.add_argument('--depth', type=int, default=1, help='配合 --tree 使用，展开层级（默认 1，设为 0 表示展开全部）')
    parser.add_argument('--no-cache', action='store_true', help='不使用本地目录树缓存，强制从接口重新拉取')
    parser.add_argument('--search', metavar='KEYWORD', help='按关键词搜索指标目录并返回可查询的目录 ID')
    parser.add_argument('--indicators', metavar='CID', help='列出指定叶子目录 ID 下的所有指标 UUID')
    parser.add_argument('--indicator', metavar='ID', help='仅查询指定指标 UUID（多个用英文逗号分隔）')
    parser.add_argument('--list-regcode', action='store_true', help='列出地区代码，默认分省，列出主要城市请加 --dbcode csnd，港澳台请加 --dbcode gatnd')
    parser.add_argument('--list-aliases', action='store_true', help='列出内置常用指标别名（如 gdp、cpi、ppi、m2、pmi）')
    parser.add_argument(
        '--dbcode',
        nargs='?',
        const='hgyd',
        default=None,
        help='数据库代码，默认: hgyd(宏观月度)，可选: hgjd(宏观季度), hgnd(宏观年度), fsyd(分省月度), fsjd(分省季度), fsnd(分省年度), csyd(城市月度), csnd(城市年度), gatyd(港澳台月度), gatnd(港澳台年度)',
    )
    parser.add_argument('--regcode', nargs='?', help='地区代码或名称（多个用英文逗号分隔，或传 all），例如: 110000、北京,上海、all')
    parser.add_argument('--format', choices=('table', 'csv', 'json'), default='table', help='输出格式（默认 table，可选 csv、json）')
    parser.add_argument('-o', '--output', metavar='PATH', help='将输出结果写入指定文件')
    parser.add_argument('zbcode', help='叶子目录 ID (cid)，可通过 --tree 或 --search 获取', nargs='?')
    parser.add_argument('date', help='查询日期，如 202601、202601,202603、202601-202606、2026（留空查最近若干期）', nargs='?')
    args = parser.parse_args()

    try:
        if args.tree:
            depth = None if args.depth <= 0 else args.depth
            if args.format == 'table' and not args.output:
                get_tree(args.zbcode, dbcode=args.dbcode or 'hgyd', depth=depth, use_cache=not args.no_cache)
            else:
                nodes = get_tree(
                    args.zbcode,
                    dbcode=args.dbcode or 'hgyd',
                    depth=depth,
                    print_tree=False,
                    use_cache=not args.no_cache,
                )
                rows = [
                    [n['id'], '叶子' if n['is_leaf'] else '目录', n['name'], n['pid'], n['level']]
                    for n in nodes
                ]
                text = _format_output(
                    rows,
                    headers=['目录 ID', '类型', '名称', '父节点 ID', '层级'],
                    fmt=args.format,
                )
                _emit_output(text, args.output)
        elif args.search:
            results = search(
                args.search,
                dbcode=args.dbcode or 'hgyd',
                print_results=False,
                use_cache=not args.no_cache,
            )
            if not results and args.format == 'table' and not args.output:
                print('未找到匹配的目录。')
            else:
                rows = [[r['cid'], r['path']] for r in results]
                text = _format_output(rows, headers=['目录 ID (cid)', '目录路径'], fmt=args.format)
                _emit_output(text, args.output)
        elif args.indicators:
            items = get_indicators(args.indicators, name=args.zbcode or '', print_list=False)
            if not items and args.format == 'table' and not args.output:
                print('未找到指标。')
            else:
                rows = [[i['id'], i['name'], i['unit']] for i in items]
                text = _format_output(rows, headers=['指标 UUID', '指标名称', '单位'], fmt=args.format)
                _emit_output(text, args.output)
        elif args.list_aliases:
            items = list_aliases()
            rows = [[i['alias'], i['dbcode'], i['cid'], i['name']] for i in items]
            text = _format_output(rows, headers=['别名', '数据库', '目录 ID (cid)', '说明'], fmt=args.format)
            _emit_output(text, args.output)
        elif args.list_regcode:
            regs = get_reg(args.dbcode or 'fsyd')
            if args.format == 'table' and not args.output:
                for n in regs:
                    print(n['code'], n['name'])
            else:
                rows = [[n['code'], n['name']] for n in regs]
                text = _format_output(rows, headers=['地区代码', '地区名称'], fmt=args.format)
                _emit_output(text, args.output)
        else:
            dbcode = _resolve_dbcode(args.dbcode, args.regcode, zbcode=args.zbcode)
            r = stats(
                args.zbcode,
                args.date,
                regcode=args.regcode,
                dbcode=dbcode,
                indicator_ids=args.indicator,
            )
            if r:
                include_reg = len(r[0]) == 6
            else:
                _, _, include_reg = _resolve_das(args.regcode, dbcode)
            if include_reg:
                headers = ['指标名称', '指标代码', '地区名称', '地区代码', '查询日期', '数值']
            else:
                headers = ['指标名称', '指标代码', '查询日期', '数值']
            text = _format_output(r, headers=headers, fmt=args.format)
            _emit_output(text, args.output)
    except CNStatsError as exc:
        print(f'错误: {exc}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
