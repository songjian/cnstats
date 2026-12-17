import json
import time
import urllib3
import requests

_header = {
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Referer': 'https://data.stats.gov.cn/easyquery.htm?cn=A01',
    'Host': 'data.stats.gov.cn',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/99.0.4844.51 Safari/537.36 Edg/99.0.1150.36',
    'X-Requested-With': 'XMLHttpRequest',
}


class CNStatsError(RuntimeError):
    """国家统计局接口请求或解析失败时抛出的异常。"""


def _random_timestamp():
    return str(int(round(time.time() * 1000)))


def _response_snippet(text, limit=200):
    cleaned = ' '.join((text or '').split())
    if len(cleaned) > limit:
        return cleaned[:limit] + '...'
    return cleaned


def easyquery(
    m='QueryData',
    dbcode='hgyd',
    rowcode='zb',
    colcode='sj',
    wds=None,
    dfwds=None,
    id=None,
    wdcode=None,
    h=None,
    timeout=15,
    verify=False,
    trust_env=False,
):
    url = 'https://data.stats.gov.cn/easyquery.htm'
    if h is not None:
        url += f'?h={h}'
    obj = {
        'm': m,
        'dbcode': dbcode,
        'rowcode': rowcode,
        'colcode': colcode,
        'wds': json.dumps([] if wds is None else wds),
        'dfwds': json.dumps([] if dfwds is None else dfwds),
        'k1': _random_timestamp(),
    }
    if id:
        obj['id'] = id
    if wdcode:
        obj['wdcode'] = wdcode

    if not verify:
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    with requests.Session() as session:
        session.trust_env = trust_env
        try:
            r = session.post(url, data=obj, headers=_header, verify=verify, timeout=timeout)
        except requests.RequestException as exc:
            raise CNStatsError(f'请求国家统计局接口失败: {exc}') from exc

    snippet = _response_snippet(r.text)
    if r.status_code == 403:
        raise CNStatsError(
            f'请求被国家统计局服务器拒绝 (HTTP 403)，可能触发了服务端 WAF/访问控制拦截。响应内容: {snippet}'
        )
    if not r.ok:
        raise CNStatsError(
            f'国家统计局接口返回错误状态码 (HTTP {r.status_code})。响应内容: {snippet}'
        )

    try:
        return r.json()
    except ValueError as exc:
        content_type = r.headers.get('Content-Type', 'unknown')
        raise CNStatsError(
            f'国家统计局接口返回了非 JSON 内容 (HTTP {r.status_code}, Content-Type: {content_type})。响应内容: {snippet}'
        ) from exc
