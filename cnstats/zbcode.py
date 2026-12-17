from .common import easyquery


def get_tree(id='zb', dbcode='hgyd', print_tree=True):
    nodes = []
    for n in easyquery(m='getTree', dbcode=dbcode, wdcode='zb', id=id):
        nodes.append(n)
        if print_tree:
            print(n['id'], n['name'])
        if n.get('isParent'):
            nodes.extend(get_tree(n['id'], dbcode, print_tree=print_tree))
    return nodes


if __name__ == '__main__':
    get_tree('zb')
