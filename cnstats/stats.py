import re
import pandas as pd

from .aliases import resolve_alias
from .common import CNStatsError, get_db_info, query_es_data
from .regcode import NATIONAL_CODE, NATIONAL_NAME, get_reg, normalize_regcode

_LEGACY_ZBCODE_RE = re.compile(r'^[A-Z][0-9A-Z]{2,10}$')
_UUID_RE = re.compile(r'^[0-9a-fA-F]{32}$')


def _format_single_date(token, freq):
    token = token.strip().upper()
    if not token:
        return ''
    if token.endswith(('MM', 'SS', 'YY')):
        return token

    if freq == 'M':
        if re.fullmatch(r'\d{6}', token):
            return f'{token}MM'
        if re.fullmatch(r'\d{4}', token):
            return f'{token}01MM-{token}12MM'
    elif freq == 'Q':
        m_q = re.fullmatch(r'(\d{4})[Q]?0?([1-4])', token)
        if m_q:
            return f'{m_q.group(1)}0{m_q.group(2)}SS'
        m_letter = re.fullmatch(r'(\d{4})([A-D])', token)
        if m_letter:
            q_num = {'A': '1', 'B': '2', 'C': '3', 'D': '4'}[m_letter.group(2)]
            return f'{m_letter.group(1)}0{q_num}SS'
        if re.fullmatch(r'\d{4}', token):
            return f'{token}01SS-{token}04SS'
    elif freq == 'Y':
        if re.fullmatch(r'\d{4}', token):
            return f'{token}YY'

    raise CNStatsError(
        f'无法解析时间参数 "{token}"（当前数据库粒度: {freq}）。'
        '示例：月度 202601 / 202601-202606 / 2026；季度 2025Q1 / 202501 / 2025；年度 2024 / 2020-2024。'
    )


def normalize_dates(datestr, freq='M'):
    """将用户友好的日期字符串或列表转换为新版 API 的 dts 列表。"""
    if datestr is None or datestr == '' or datestr == []:
        return []

    if isinstance(datestr, (list, tuple)):
        raw_tokens = [str(item) for item in datestr]
    else:
        raw_tokens = [part.strip() for part in str(datestr).split(',') if part.strip()]

    dts = []
    for token in raw_tokens:
        if '-' in token and not token.startswith('-'):
            parts = [p.strip() for p in token.split('-', 1)]
            start = _format_single_date(parts[0], freq)
            end = _format_single_date(parts[1], freq)
            # 若输入 2024-2025 且粒度为月度，取起点首月至终点末月
            if '-' in start:
                start = start.split('-', 1)[0]
            if '-' in end:
                end = end.split('-', 1)[1]
            dts.append(f'{start}-{end}')
        else:
            dts.append(_format_single_date(token, freq))
    return dts


def _format_period_code(code):
    if not code:
        return ''
    if code.endswith('MM'):
        return code[:-2]
    if code.endswith('YY'):
        return code[:-2]
    if code.endswith('SS') and len(code) == 8:
        return f'{code[:4]}Q{int(code[4:6])}'
    return code


def _resolve_das(regcode, dbcode):
    """将单个地区、多个地区（逗号分隔或列表）或 'all' 转为 API 的 das 参数与地区映射。"""
    if regcode is None:
        return [{'text': NATIONAL_NAME, 'value': NATIONAL_CODE}], {}, False

    if isinstance(regcode, str):
        raw_str = regcode.strip()
        if not raw_str:
            return [{'text': NATIONAL_NAME, 'value': NATIONAL_CODE}], {}, False
        if raw_str.lower() == 'all':
            db = get_db_info(dbcode)
            if db['code'] in ('1', '2', '3'):
                raise CNStatsError(
                    f'宏观数据库 "{dbcode}" 不支持 regcode="all"，请指定分省/城市/港澳台数据库（如 fsyd/csyd/gatyd）。'
                )
            regions = get_reg(dbcode)
            das = [{'text': r['name'], 'value': r['full_code']} for r in regions]
            code_to_name = {r['full_code']: r['name'] for r in regions}
            return das, code_to_name, True
        raw_tokens = [part.strip() for part in raw_str.split(',') if part.strip()]
    elif isinstance(regcode, (list, tuple)):
        raw_tokens = [str(part).strip() for part in regcode if part is not None and str(part).strip()]
        if not raw_tokens:
            return [{'text': NATIONAL_NAME, 'value': NATIONAL_CODE}], {}, False
    else:
        raw_tokens = [str(regcode).strip()]

    das = []
    code_to_name = {}
    seen = set()
    for token in raw_tokens:
        full_code, reg_text = normalize_regcode(token)
        if full_code in seen:
            continue
        seen.add(full_code)
        das.append({'text': reg_text, 'value': full_code})
        if reg_text:
            code_to_name[full_code] = reg_text

    if not das:
        return [{'text': NATIONAL_NAME, 'value': NATIONAL_CODE}], {}, False
    include_reg = any(d['value'] != NATIONAL_CODE for d in das)
    return das, code_to_name, include_reg


def stats(
    zbcode,
    datestr=None,
    regcode=None,
    dbcode=None,
    as_df=False,
    indicator_ids=None,
    h=None,
):
    """查询国家统计局新版接口数据。

    Args:
        zbcode: 叶子目录 UUID (cid) 或常用指标别名（如 'm2'、'cpi'、'ppi'、'pmi'、'gdp'、'retail'、'industry'、'fs_cpi'、'cs_cpi'）。
        datestr: 查询时间，如 '202601'、'202601,202603'、'202601-202606'、'2026'；为空则返回最近若干期。
        regcode: 地区代码（6位或12位）或中文名称（如 '110000'、'北京市'、'青岛'）；
            也支持多个地区（如 '北京,上海' 或 ['北京', '上海']）或 'all'（当前数据库全部地区）。
        dbcode: 数据库代码，默认 'hgyd'（传入别名时默认使用别名对应数据库）。
        as_df: 为 True 时返回 pandas.DataFrame。
        indicator_ids: 可选，单个指标 UUID 或列表，仅返回该目录下指定指标。
        h: 保留兼容参数（新版接口已不使用）。
    """
    _ = h  # 保留参数签名兼容旧调用
    if not zbcode or not str(zbcode).strip():
        raise CNStatsError('请提供叶子目录 ID (zbcode/cid) 或常用别名，可通过 cnstats --search 或 cnstats --list-aliases 查找。')

    raw_zb = str(zbcode).strip()
    alias = resolve_alias(raw_zb)
    if alias:
        cid = alias['cid']
        effective_dbcode = alias['dbcode'] if dbcode is None else dbcode
    else:
        cid = raw_zb
        effective_dbcode = 'hgyd' if dbcode is None else dbcode

    if _LEGACY_ZBCODE_RE.fullmatch(cid) and not _UUID_RE.fullmatch(cid):
        raise CNStatsError(
            f'"{cid}" 是旧版 easyquery.htm 的指标代码。国家统计局已停用旧接口并改为 32 位 UUID 目录/指标体系，'
            f'请先运行 `cnstats --search <关键词> --dbcode {effective_dbcode}` 或 `cnstats --tree --dbcode {effective_dbcode}` 获取新版目录 ID。'
        )

    db = get_db_info(effective_dbcode)
    dts = normalize_dates(datestr, freq=db['freq'])

    if isinstance(indicator_ids, str):
        ind_list = [i.strip() for i in indicator_ids.split(',') if i.strip()]
    elif indicator_ids:
        ind_list = list(indicator_ids)
    else:
        ind_list = []

    das, code_to_name, include_reg = _resolve_das(regcode, effective_dbcode)
    is_single_period = len(dts) == 1 and '-' not in dts[0]

    result = []
    if len(das) > 1 and is_single_period:
        # 新版接口 showType='1' 仅返回第一个地区；单期多地区改用 showType='2' 一次拉取全部地区
        groups = query_es_data(
            cid=cid,
            indicator_ids=ind_list,
            dts=dts,
            das=das,
            dbcode=effective_dbcode,
            show_type='2',
        )
        for group in groups:
            da_code = group.get('code') or ''
            short_code = da_code[:6] if len(da_code) == 12 and da_code.endswith('000000') else da_code
            group_da_name = group.get('name') or code_to_name.get(da_code) or short_code
            for item in group.get('values') or []:
                zb_name = (item.get('i_showname') or item.get('_name') or '').strip()
                zb_id = item.get('_id') or ''
                val = '' if item.get('value') is None else str(item.get('value'))
                period_code = _format_period_code(item.get('dt') or dts[0])
                da_name = item.get('da_name') or group_da_name
                result.append([zb_name, zb_id, da_name, short_code, period_code, val])
    else:
        # 多期/区间/默认最近若干期时，showType='2' 仅返回单期；按地区逐个请求并复用 Session
        das_batches = [[da] for da in das] if len(das) > 1 else [das]
        for batch in das_batches:
            periods = query_es_data(
                cid=cid,
                indicator_ids=ind_list,
                dts=dts,
                das=batch,
                dbcode=effective_dbcode,
            )
            for period in periods:
                period_code = _format_period_code(period.get('code', ''))
                for item in period.get('values') or []:
                    zb_name = (item.get('i_showname') or item.get('_name') or '').strip()
                    zb_id = item.get('_id') or ''
                    val = '' if item.get('value') is None else str(item.get('value'))
                    if include_reg:
                        da_code = item.get('da') or batch[0]['value']
                        short_code = da_code[:6] if len(da_code) == 12 and da_code.endswith('000000') else da_code
                        da_name = item.get('da_name') or code_to_name.get(da_code) or short_code
                        result.append([zb_name, zb_id, da_name, short_code, period_code, val])
                    else:
                        result.append([zb_name, zb_id, period_code, val])

    if as_df:
        if include_reg:
            columns = ['指标名称', '指标代码', '地区名称', '地区代码', '查询日期', '数值']
        else:
            columns = ['指标名称', '指标代码', '查询日期', '数值']
        df = pd.DataFrame(result, columns=columns)
        if '数值' in df.columns:
            df['数值'] = pd.to_numeric(df['数值'], errors='coerce')
        return df

    return result
