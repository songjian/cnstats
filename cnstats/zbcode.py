from .common import get_db_info, query_indicators, query_tree


def _fetch_tree(pid, dbcode, use_cache=True):
    if use_cache:
        return query_tree(pid=pid, dbcode=dbcode)
    return query_tree(pid=pid, dbcode=dbcode, use_cache=False)


def get_tree(id=None, dbcode='hgyd', depth=1, print_tree=True, use_cache=True):
    """查看指定数据库或父目录 ID 下的目录树（默认展开 1 层，depth=None 为递归全部）。"""
    db = get_db_info(dbcode)
    pid = db['root_id'] if (id is None or id == '' or id == 'zb') else id

    collected = []

    def _walk(current_pid, level):
        nodes = _fetch_tree(current_pid, dbcode, use_cache=use_cache)
        for node in nodes:
            node_id = node.get('_id', '')
            node_name = (node.get('name') or '').strip()
            is_leaf = bool(node.get('isLeaf'))
            item = {
                'id': node_id,
                'name': node_name,
                'is_leaf': is_leaf,
                'pid': current_pid,
                'level': level,
            }
            collected.append(item)
            if print_tree:
                indent = '  ' * (level - 1)
                tag = '[叶子]' if is_leaf else '[目录]'
                print(f'{indent}{node_id} {tag} {node_name}')
            if not is_leaf and (depth is None or level < depth):
                _walk(node_id, level + 1)

    _walk(pid, 1)
    return collected


def get_indicators(cid, name='', print_list=False):
    """查询叶子目录 cid 下的指标列表。"""
    items = query_indicators(cid=cid, name=name)
    results = []
    for ind in items:
        entry = {
            'id': ind.get('_id', ''),
            'name': (ind.get('i_showname') or ind.get('_name') or '').strip(),
            'unit': (ind.get('du_name') or '').strip(),
            'cid': ind.get('catalogid') or cid,
            'start_date': ind.get('daterange_sdate') or '',
            'end_date': ind.get('daterange_edate') or '',
        }
        results.append(entry)
        if print_list:
            unit_part = f' ({entry["unit"]})' if entry['unit'] else ''
            print(f'{entry["id"]} {entry["name"]}{unit_part}')
    return results


def search(keyword, dbcode='hgyd', max_depth=3, print_results=False, use_cache=True):
    """按关键词搜索指定数据库下的目录（命中父目录时自动展开到叶子目录以便直接查询）。"""
    if not keyword or not str(keyword).strip():
        return []
    kw = str(keyword).strip().lower()
    db = get_db_info(dbcode)
    matches = []
    seen = set()

    def _collect_leaves(pid, path_parts):
        for node in _fetch_tree(pid, dbcode, use_cache=use_cache):
            node_id = node.get('_id', '')
            node_name = (node.get('name') or '').strip()
            cur_path = path_parts + [node_name]
            if node.get('isLeaf'):
                if node_id not in seen:
                    seen.add(node_id)
                    matches.append({
                        'cid': node_id,
                        'name': node_name,
                        'path': ' / '.join(cur_path),
                        'dbcode': dbcode,
                    })
            else:
                _collect_leaves(node_id, cur_path)

    def _walk(pid, level, path_parts):
        for node in _fetch_tree(pid, dbcode, use_cache=use_cache):
            node_id = node.get('_id', '')
            node_name = (node.get('name') or '').strip()
            cur_path = path_parts + [node_name]
            is_leaf = bool(node.get('isLeaf'))
            if kw in node_name.lower():
                if is_leaf:
                    if node_id not in seen:
                        seen.add(node_id)
                        matches.append({
                            'cid': node_id,
                            'name': node_name,
                            'path': ' / '.join(cur_path),
                            'dbcode': dbcode,
                        })
                else:
                    _collect_leaves(node_id, cur_path)
            elif not is_leaf and level < max_depth:
                _walk(node_id, level + 1, cur_path)

    _walk(db['root_id'], 1, [db['name']])

    if print_results:
        for m in matches:
            print(f'{m["cid"]} {m["path"]}')
    return matches


if __name__ == '__main__':
    get_tree()
