from .common import easyquery


def get_reg(dbcode='fsyd'):
    wds = [{"wdcode": "zb", "valuecode": "A01010101"}]
    ret = easyquery(dbcode=dbcode, rowcode='reg', wds=wds)
    if ret.get('returncode') == 200:
        for node in ret.get('returndata', {}).get('wdnodes', []):
            if node.get('wdcode') == 'reg':
                return node.get('nodes', [])
    return []


if __name__ == '__main__':
    for n in get_reg():
        print(n['code'], n['name'])
