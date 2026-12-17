from cnstats.regcode import get_reg, normalize_regcode


def test_get_reg_provinces():
    provinces = get_reg()
    assert isinstance(provinces, list)
    assert len(provinces) == 31
    beijing = next((p for p in provinces if p['code'] == '110000'), None)
    assert beijing is not None
    assert beijing['name'] == '北京市'
    assert beijing['full_code'] == '110000000000'


def test_get_reg_cities():
    cities = get_reg(dbcode='csnd')
    assert isinstance(cities, list)
    assert len(cities) == 36
    qingdao = next((c for c in cities if c['code'] == '370200'), None)
    assert qingdao is not None
    assert qingdao['name'] == '青岛'
    assert qingdao['full_code'] == '370200000000'


def test_normalize_regcode():
    assert normalize_regcode(None) == ('000000000000', '全国')
    assert normalize_regcode('110000') == ('110000000000', '北京市')
    assert normalize_regcode('110000000000') == ('110000000000', '北京市')
    assert normalize_regcode('北京市') == ('110000000000', '北京市')
    assert normalize_regcode('北京') == ('110000000000', '北京')
    assert normalize_regcode('青岛') == ('370200000000', '青岛')
