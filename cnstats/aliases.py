ALIASES = {
    'm2': {
        'cid': '82130c6621a745cda3d64b090e733383',
        'dbcode': 'hgyd',
        'name': '货币供应量 (M0/M1/M2)',
    },
    'money': {
        'cid': '82130c6621a745cda3d64b090e733383',
        'dbcode': 'hgyd',
        'name': '货币供应量 (M0/M1/M2)',
    },
    'cpi': {
        'cid': '5c7452825c7c4dcba391db5ca7f335c5',
        'dbcode': 'hgyd',
        'name': '全国居民消费价格分类指数 (上年同月=100, 2026-)',
    },
    'ppi': {
        'cid': '60e8b361f11c4a878c652a6487a25561',
        'dbcode': 'hgyd',
        'name': '工业生产者出厂价格指数 (上年同月=100)',
    },
    'pmi': {
        'cid': '93ffbb1aa85740d3aa2618371508b606',
        'dbcode': 'hgyd',
        'name': '制造业采购经理指数 (PMI)',
    },
    'retail': {
        'cid': 'd0cb882c7f27443ab6b3ef9421901961',
        'dbcode': 'hgyd',
        'name': '社会消费品零售总额',
    },
    'industry': {
        'cid': '3f2e14f0542348ed9fe02476eca3450b',
        'dbcode': 'hgyd',
        'name': '规上工业增加值增长速度',
    },
    'gdp': {
        'cid': '28d936104e304aa191e338eb82b6dc09',
        'dbcode': 'hgjd',
        'name': '国内生产总值 (现价, 季度)',
    },
    'fs_cpi': {
        'cid': 'b5e122302ad745358ba7415bd4a22c2f',
        'dbcode': 'fsyd',
        'name': '分省居民消费价格分类指数 (上年同月=100, 2026-)',
    },
    'cs_cpi': {
        'cid': '3b43f584bb8e4f3baa8aeeb75fe5705c',
        'dbcode': 'csyd',
        'name': '36个城市居民消费价格分类指数 (上年同月=100, 2026-)',
    },
}


def resolve_alias(name):
    """若 name 匹配内置常用指标别名（大小写不敏感），返回对应配置 dict；否则返回 None。"""
    if not name:
        return None
    entry = ALIASES.get(str(name).strip().lower())
    return dict(entry) if entry else None


def list_aliases():
    """返回全部内置常用指标别名列表。"""
    return [
        {'alias': key, 'cid': meta['cid'], 'dbcode': meta['dbcode'], 'name': meta['name']}
        for key, meta in ALIASES.items()
    ]
