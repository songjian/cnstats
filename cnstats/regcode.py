from .common import CNStatsError

NATIONAL_CODE = '000000000000'
NATIONAL_NAME = '全国'

PROVINCES = [
    {'code': '110000', 'full_code': '110000000000', 'name': '北京市'},
    {'code': '120000', 'full_code': '120000000000', 'name': '天津市'},
    {'code': '130000', 'full_code': '130000000000', 'name': '河北省'},
    {'code': '140000', 'full_code': '140000000000', 'name': '山西省'},
    {'code': '150000', 'full_code': '150000000000', 'name': '内蒙古自治区'},
    {'code': '210000', 'full_code': '210000000000', 'name': '辽宁省'},
    {'code': '220000', 'full_code': '220000000000', 'name': '吉林省'},
    {'code': '230000', 'full_code': '230000000000', 'name': '黑龙江省'},
    {'code': '310000', 'full_code': '310000000000', 'name': '上海市'},
    {'code': '320000', 'full_code': '320000000000', 'name': '江苏省'},
    {'code': '330000', 'full_code': '330000000000', 'name': '浙江省'},
    {'code': '340000', 'full_code': '340000000000', 'name': '安徽省'},
    {'code': '350000', 'full_code': '350000000000', 'name': '福建省'},
    {'code': '360000', 'full_code': '360000000000', 'name': '江西省'},
    {'code': '370000', 'full_code': '370000000000', 'name': '山东省'},
    {'code': '410000', 'full_code': '410000000000', 'name': '河南省'},
    {'code': '420000', 'full_code': '420000000000', 'name': '湖北省'},
    {'code': '430000', 'full_code': '430000000000', 'name': '湖南省'},
    {'code': '440000', 'full_code': '440000000000', 'name': '广东省'},
    {'code': '450000', 'full_code': '450000000000', 'name': '广西壮族自治区'},
    {'code': '460000', 'full_code': '460000000000', 'name': '海南省'},
    {'code': '500000', 'full_code': '500000000000', 'name': '重庆市'},
    {'code': '510000', 'full_code': '510000000000', 'name': '四川省'},
    {'code': '520000', 'full_code': '520000000000', 'name': '贵州省'},
    {'code': '530000', 'full_code': '530000000000', 'name': '云南省'},
    {'code': '540000', 'full_code': '540000000000', 'name': '西藏自治区'},
    {'code': '610000', 'full_code': '610000000000', 'name': '陕西省'},
    {'code': '620000', 'full_code': '620000000000', 'name': '甘肃省'},
    {'code': '630000', 'full_code': '630000000000', 'name': '青海省'},
    {'code': '640000', 'full_code': '640000000000', 'name': '宁夏回族自治区'},
    {'code': '650000', 'full_code': '650000000000', 'name': '新疆维吾尔自治区'},
]

CITIES = [
    {'code': '110000', 'full_code': '110000000000', 'name': '北京'},
    {'code': '120000', 'full_code': '120000000000', 'name': '天津'},
    {'code': '130100', 'full_code': '130100000000', 'name': '石家庄'},
    {'code': '140100', 'full_code': '140100000000', 'name': '太原'},
    {'code': '150100', 'full_code': '150100000000', 'name': '呼和浩特'},
    {'code': '210100', 'full_code': '210100000000', 'name': '沈阳'},
    {'code': '210200', 'full_code': '210200000000', 'name': '大连'},
    {'code': '220100', 'full_code': '220100000000', 'name': '长春'},
    {'code': '230100', 'full_code': '230100000000', 'name': '哈尔滨'},
    {'code': '310000', 'full_code': '310000000000', 'name': '上海'},
    {'code': '320100', 'full_code': '320100000000', 'name': '南京'},
    {'code': '330100', 'full_code': '330100000000', 'name': '杭州'},
    {'code': '330200', 'full_code': '330200000000', 'name': '宁波'},
    {'code': '340100', 'full_code': '340100000000', 'name': '合肥'},
    {'code': '350100', 'full_code': '350100000000', 'name': '福州'},
    {'code': '350200', 'full_code': '350200000000', 'name': '厦门'},
    {'code': '360100', 'full_code': '360100000000', 'name': '南昌'},
    {'code': '370100', 'full_code': '370100000000', 'name': '济南'},
    {'code': '370200', 'full_code': '370200000000', 'name': '青岛'},
    {'code': '410100', 'full_code': '410100000000', 'name': '郑州'},
    {'code': '420100', 'full_code': '420100000000', 'name': '武汉'},
    {'code': '430100', 'full_code': '430100000000', 'name': '长沙'},
    {'code': '440100', 'full_code': '440100000000', 'name': '广州'},
    {'code': '440300', 'full_code': '440300000000', 'name': '深圳'},
    {'code': '450100', 'full_code': '450100000000', 'name': '南宁'},
    {'code': '460100', 'full_code': '460100000000', 'name': '海口'},
    {'code': '500000', 'full_code': '500000000000', 'name': '重庆'},
    {'code': '510100', 'full_code': '510100000000', 'name': '成都'},
    {'code': '520100', 'full_code': '520100000000', 'name': '贵阳'},
    {'code': '530100', 'full_code': '530100000000', 'name': '昆明'},
    {'code': '540100', 'full_code': '540100000000', 'name': '拉萨'},
    {'code': '610100', 'full_code': '610100000000', 'name': '西安'},
    {'code': '620100', 'full_code': '620100000000', 'name': '兰州'},
    {'code': '630100', 'full_code': '630100000000', 'name': '西宁'},
    {'code': '640100', 'full_code': '640100000000', 'name': '银川'},
    {'code': '650100', 'full_code': '650100000000', 'name': '乌鲁木齐'},
]

GAT_REGIONS = [
    {'code': '710000', 'full_code': '710000000000', 'name': '中国台湾'},
    {'code': '810000', 'full_code': '810000000000', 'name': '中国香港'},
    {'code': '820000', 'full_code': '820000000000', 'name': '中国澳门'},
]

_GAT_FULL_CODES = {item['full_code'] for item in GAT_REGIONS}
_ALL_REGIONS = PROVINCES + CITIES + GAT_REGIONS


def get_reg(dbcode='fsyd'):
    """返回国家统计局标准分省（31 省）、主要城市（36 城）或港澳台地区代码列表。"""
    key = str(dbcode or 'fsyd').strip().lower()
    if key.startswith('gat') or key in ('9', '10'):
        return [dict(item) for item in GAT_REGIONS]
    if key.startswith('cs') or key in ('7', '8'):
        return [dict(item) for item in CITIES]
    return [dict(item) for item in PROVINCES]


def normalize_regcode(regcode):
    """将 6 位代码、12 位代码或中文地区名统一转为新版接口所需的 12 位代码与名称。"""
    if regcode is None or str(regcode).strip() == '':
        return NATIONAL_CODE, NATIONAL_NAME

    raw = str(regcode).strip()
    if raw in ('全国', NATIONAL_CODE, '000000'):
        return NATIONAL_CODE, NATIONAL_NAME

    if raw.isdigit():
        if len(raw) == 6:
            full_code = raw + '000000'
        elif len(raw) == 12:
            full_code = raw
        else:
            raise CNStatsError(f'地区代码格式不正确: "{regcode}"，请使用 6 位/12 位行政区划代码或中文地区名。')
        for item in _ALL_REGIONS:
            if item['full_code'] == full_code:
                return full_code, item['name']
        return full_code, ''

    # 按中文名精确匹配，其次前缀/简称匹配（如 "北京" -> "北京市"、"青岛市" -> "青岛"、"香港特别行政区" -> "中国香港"）
    stripped = raw.removeprefix('中国').removesuffix('特别行政区').rstrip('省市')
    for item in _ALL_REGIONS:
        if item['name'] == raw:
            return item['full_code'], item['name']
    if stripped:
        for item in _ALL_REGIONS:
            item_stripped = item['name'].removeprefix('中国').removesuffix('特别行政区').rstrip('省市')
            if item['name'].startswith(stripped) or stripped == item_stripped:
                return item['full_code'], item['name']

    raise CNStatsError(f'未识别的地区: "{regcode}"，可使用 cnstats --list-regcode 查看支持的地区代码。')


def is_gat_code(full_code):
    return full_code in _GAT_FULL_CODES


def is_province_code(full_code):
    return (
        len(full_code) == 12
        and full_code.endswith('0000000000')
        and full_code != NATIONAL_CODE
        and full_code not in _GAT_FULL_CODES
    )


if __name__ == '__main__':
    for n in get_reg():
        print(n['code'], n['name'])
