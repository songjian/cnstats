import pandas as pd
import pytest

from cnstats import CNStatsError, stats

M2_CID = '82130c6621a745cda3d64b090e733383'
CPI_NATIONAL_CID = '5c7452825c7c4dcba391db5ca7f335c5'
CPI_NATIONAL_IND = '53180dfb9c14411ba4b762307c85920c'
CPI_PROV_CID = 'b5e122302ad745358ba7415bd4a22c2f'
CPI_PROV_IND = '02d75ee002764e2ea53f263e52109e8f'
CPI_CITY_CID = '3b43f584bb8e4f3baa8aeeb75fe5705c'
CPI_CITY_IND = '774ec7717f9c4108bef8bff32cafe018'
GDP_QUARTER_CID = '28d936104e304aa191e338eb82b6dc09'
GAT_POP_CID = 'ae4ef8d257994cdd97ddb65c0d5b7892'
GAT_POP_IND = 'fc79504ae41d4b1e9eecf8b24bc0cab1'


@pytest.mark.vcr
def test_stats_m2_all_indicators():
    result = stats(M2_CID, '202601')
    assert isinstance(result, list)
    assert len(result) >= 4
    assert len(result[0]) == 4
    assert any('货币' in row[0] for row in result)
    assert all(row[2] == '202601' for row in result)


@pytest.mark.vcr
def test_stats_multi_period():
    result = stats(CPI_NATIONAL_CID, '202601,202606', indicator_ids=CPI_NATIONAL_IND)
    assert isinstance(result, list)
    dates = [row[2] for row in result]
    assert '202601' in dates
    assert '202606' in dates
    assert len(result) == 2


@pytest.mark.vcr
def test_stats_quarterly_gdp():
    result = stats(GDP_QUARTER_CID, '2025Q1-2025Q4', dbcode='hgjd')
    assert isinstance(result, list)
    assert len(result) > 0
    assert any(row[2].startswith('2025Q') for row in result)


@pytest.mark.vcr
def test_stats_provincial_regcode():
    result = stats(CPI_PROV_CID, '202601', regcode='110000', dbcode='fsyd', indicator_ids=CPI_PROV_IND)
    assert isinstance(result, list)
    assert len(result) == 1
    assert len(result[0]) == 6
    assert '北京' in result[0][2]
    assert result[0][3] == '110000'
    assert result[0][4] == '202601'


@pytest.mark.vcr
def test_stats_city_by_name():
    result = stats(CPI_CITY_CID, '202601', regcode='青岛', dbcode='csyd', indicator_ids=CPI_CITY_IND)
    assert isinstance(result, list)
    assert len(result) == 1
    assert len(result[0]) == 6
    assert '青岛' in result[0][2]
    assert result[0][3] == '370200'


@pytest.mark.vcr
def test_stats_as_df():
    df1 = stats(CPI_NATIONAL_CID, '202601', as_df=True, indicator_ids=CPI_NATIONAL_IND)
    assert isinstance(df1, pd.DataFrame)
    assert not df1.empty
    assert list(df1.columns) == ['指标名称', '指标代码', '查询日期', '数值']
    assert pd.api.types.is_numeric_dtype(df1['数值'])

    df2 = stats(CPI_PROV_CID, '202601', regcode='北京', dbcode='fsyd', as_df=True, indicator_ids=CPI_PROV_IND)
    assert isinstance(df2, pd.DataFrame)
    assert not df2.empty
    assert list(df2.columns) == ['指标名称', '指标代码', '地区名称', '地区代码', '查询日期', '数值']
    assert df2['地区代码'].iloc[0] == '110000'


def test_legacy_code_gives_helpful_error():
    with pytest.raises(CNStatsError, match='旧版 easyquery.htm'):
        stats('A0D01', '202601')


@pytest.mark.vcr
def test_stats_gatnd_all_regions():
    result = stats(GAT_POP_CID, '2023', regcode='all', dbcode='gatnd', indicator_ids=GAT_POP_IND)
    assert len(result) == 3
    by_code = {row[3]: row for row in result}
    assert set(by_code.keys()) == {'710000', '810000', '820000'}
    assert by_code['810000'][2] == '中国香港'
    assert by_code['820000'][2] == '中国澳门'
    assert by_code['710000'][2] == '中国台湾'
    assert by_code['810000'][4] == '2023'
    assert by_code['810000'][5] != ''


@pytest.mark.vcr
def test_stats_fsyd_multi_region():
    result = stats(
        CPI_PROV_CID,
        '202601',
        regcode=['北京', '上海'],
        dbcode='fsyd',
        indicator_ids=CPI_PROV_IND,
    )
    assert len(result) == 2
    assert {row[3] for row in result} == {'110000', '310000'}
    assert all(row[4] == '202601' for row in result)


@pytest.mark.vcr
def test_stats_fsyd_all_31_provinces():
    result = stats(
        CPI_PROV_CID,
        '202601',
        regcode='all',
        dbcode='fsyd',
        indicator_ids=CPI_PROV_IND,
    )
    assert len(result) == 31
    assert len({row[3] for row in result}) == 31
    assert all(row[4] == '202601' for row in result)


@pytest.mark.vcr
def test_stats_fsyd_multi_region_range():
    result = stats(
        CPI_PROV_CID,
        '202601-202602',
        regcode=['北京', '上海'],
        dbcode='fsyd',
        indicator_ids=CPI_PROV_IND,
    )
    assert len(result) == 4
    assert {(row[3], row[4]) for row in result} == {
        ('110000', '202601'),
        ('110000', '202602'),
        ('310000', '202601'),
        ('310000', '202602'),
    }
