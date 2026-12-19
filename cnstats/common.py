import json
import os
import tempfile
import threading
import time
from pathlib import Path

import requests

API_BASE_URL = 'https://data.stats.gov.cn/dg/website/publicrelease/web/external'
DEFAULT_TREE_CACHE_TTL = 7 * 24 * 3600

_sessions_lock = threading.Lock()
_sessions = {}
_cache_lock = threading.Lock()
_tree_cache_mem = {}

DEFAULT_HEADERS = {
    'Referer': 'https://data.stats.gov.cn/dg/website/page.html',
    'X-Requested-With': 'XMLHttpRequest',
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
}

DB_CODES = {
    'hgyd': {'code': '1', 'root_id': 'fc982599aa684be7969d7b90b1bd0e84', 'freq': 'M', 'name': '宏观月度'},
    'hgjd': {'code': '2', 'root_id': 'a94b8b7365a94874968cabbe392cf679', 'freq': 'Q', 'name': '宏观季度'},
    'hgnd': {'code': '3', 'root_id': '884c062607104a91967b22742537f44f', 'freq': 'Y', 'name': '宏观年度'},
    'fsyd': {'code': '4', 'root_id': 'f4c6cd795fea436c807163397dd36b98', 'freq': 'M', 'name': '分省月度'},
    'fsjd': {'code': '5', 'root_id': '854f819b04104191a5ae2f2cba270e6c', 'freq': 'Q', 'name': '分省季度'},
    'fsnd': {'code': '6', 'root_id': 'c4d82af16c3d4f0cb4f09d4af7d5888e', 'freq': 'Y', 'name': '分省年度'},
    'csyd': {'code': '7', 'root_id': '327ecbb2e6b14c669da1e99e39faa24c', 'freq': 'M', 'name': '主要城市月度价格'},
    'csnd': {'code': '8', 'root_id': '2d06bab01494417e9052ef0f8d93e23e', 'freq': 'Y', 'name': '主要城市年度数据'},
    'gatyd': {'code': '9', 'root_id': 'bbf7c2c592a140e295423bc2e7f5cd36', 'freq': 'M', 'name': '港澳台月度数据'},
    'gatnd': {'code': '10', 'root_id': 'df5df037aa03435888766cde0aa303dd', 'freq': 'Y', 'name': '港澳台年度数据'},
}

_CODE_TO_DB = {meta['code']: key for key, meta in DB_CODES.items()}


class CNStatsError(RuntimeError):
    """国家统计局接口请求或解析失败时抛出的异常。"""


def get_db_info(dbcode='hgyd'):
    """解析数据库代码，支持 hgyd/fsnd 等别名或新版数字编号 1..10。"""
    key = str(dbcode or 'hgyd').strip().lower()
    if key in DB_CODES:
        return DB_CODES[key]
    if key in _CODE_TO_DB:
        return DB_CODES[_CODE_TO_DB[key]]
    supported = ', '.join(DB_CODES.keys())
    raise CNStatsError(f'不支持的数据库代码 "{dbcode}"，可选值: {supported}')


def _session_key(trust_env, verify):
    verify_key = verify if isinstance(verify, bool) else str(verify)
    return (bool(trust_env), verify_key)


def get_session(trust_env=False, verify=True):
    """获取可复用的 requests.Session，按 trust_env 与 TLS verify 策略隔离连接池。"""
    key = _session_key(trust_env, verify)
    with _sessions_lock:
        session = _sessions.get(key)
        if session is None:
            session = requests.Session()
            session.trust_env = bool(trust_env)
            _sessions[key] = session
        return session


def close_sessions():
    """关闭并清空所有复用的 requests.Session。"""
    with _sessions_lock:
        sessions = list(_sessions.values())
        _sessions.clear()
    for session in sessions:
        session.close()


def get_cache_dir():
    """返回本地缓存目录路径。"""
    xdg_cache = os.environ.get('XDG_CACHE_HOME')
    base = Path(xdg_cache) if xdg_cache else Path.home() / '.cache'
    return base / 'cnstats'


def _tree_cache_path(db_num_code):
    return get_cache_dir() / f'tree_{db_num_code}.json'


def _load_tree_cache(path):
    cache_key = str(path)
    try:
        st = path.stat()
        sig = (st.st_mtime_ns, st.st_size)
    except OSError:
        _tree_cache_mem.pop(cache_key, None)
        return {'nodes': {}}

    cached = _tree_cache_mem.get(cache_key)
    if cached is not None and cached[0] == sig:
        return cached[1]

    try:
        with path.open('r', encoding='utf-8') as f:
            payload = json.load(f)
        if isinstance(payload, dict) and isinstance(payload.get('nodes'), dict):
            _tree_cache_mem[cache_key] = (sig, payload)
            return payload
    except (OSError, ValueError):
        pass
    _tree_cache_mem.pop(cache_key, None)
    return {'nodes': {}}


def _save_tree_cache(path, payload):
    tmp_path = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding='utf-8',
            dir=path.parent,
            prefix=f'{path.name}.',
            suffix='.tmp',
            delete=False,
        ) as f:
            tmp_path = f.name
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp_path, path)
        try:
            st = path.stat()
            _tree_cache_mem[str(path)] = ((st.st_mtime_ns, st.st_size), payload)
        except OSError:
            _tree_cache_mem.pop(str(path), None)
    except OSError:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def clear_tree_cache(dbcode=None):
    """清除目录树本地缓存。指定 dbcode 时仅清除该库缓存，否则清除全部。"""
    try:
        cache_dir = get_cache_dir()
    except (RuntimeError, OSError):
        return
    with _cache_lock:
        if dbcode is not None:
            db = get_db_info(dbcode)
            targets = [cache_dir / f'tree_{db["code"]}.json']
        else:
            targets = list(cache_dir.glob('tree_*.json')) if cache_dir.exists() else []
            _tree_cache_mem.clear()
        for path in targets:
            _tree_cache_mem.pop(str(path), None)
            try:
                path.unlink()
            except OSError:
                pass


def _response_snippet(text, limit=200):
    cleaned = ' '.join((text or '').split())
    if len(cleaned) > limit:
        return cleaned[:limit] + '...'
    return cleaned


_RETRYABLE_STATUS_CODES = (429, 500, 502, 503, 504)
_MAX_RETRY_AFTER_SECONDS = 10.0


def _parse_retry_after(headers):
    value = headers.get('Retry-After') if headers else None
    if not value:
        return None
    try:
        delay = float(str(value).strip())
        return delay if delay >= 0 else None
    except ValueError:
        return None


def request_json(
    method,
    endpoint,
    params=None,
    json_body=None,
    timeout=15,
    verify=True,
    trust_env=False,
    retries=2,
    backoff=0.5,
):
    url = f'{API_BASE_URL}/{endpoint.lstrip("/")}'
    session = get_session(trust_env=trust_env, verify=verify)
    max_attempts = max(1, int(retries) + 1)

    r = None
    for attempt in range(max_attempts):
        try:
            r = session.request(
                method=method,
                url=url,
                params=params,
                json=json_body,
                headers=DEFAULT_HEADERS,
                verify=verify,
                timeout=timeout,
            )
        except requests.exceptions.SSLError as exc:
            raise CNStatsError(f'请求国家统计局接口失败: {exc}') from exc
        except (requests.Timeout, requests.ConnectionError) as exc:
            if attempt + 1 < max_attempts:
                time.sleep(backoff * (2 ** attempt))
                continue
            raise CNStatsError(f'请求国家统计局接口失败: {exc}') from exc
        except requests.RequestException as exc:
            raise CNStatsError(f'请求国家统计局接口失败: {exc}') from exc

        if r.status_code in _RETRYABLE_STATUS_CODES and attempt + 1 < max_attempts:
            delay = backoff * (2 ** attempt)
            retry_after = _parse_retry_after(r.headers) if r.status_code in (429, 503) else None
            if retry_after is not None:
                if retry_after > _MAX_RETRY_AFTER_SECONDS:
                    break
                delay = max(delay, retry_after)
            time.sleep(delay)
            continue
        break

    snippet = _response_snippet(r.text)
    if r.status_code == 403:
        raise CNStatsError(
            f'请求被国家统计局服务器拒绝 (HTTP 403)，可能触发了服务端访问控制拦截。响应内容: {snippet}'
        )
    if not r.ok:
        raise CNStatsError(
            f'国家统计局接口返回错误状态码 (HTTP {r.status_code})。响应内容: {snippet}'
        )

    try:
        payload = r.json()
    except ValueError as exc:
        if 'Please enable JavaScript' in (r.text or ''):
            raise CNStatsError(
                '触发国家统计局服务端安全验证/频率限制（要求浏览器执行 JavaScript），请降低请求频率或稍后再试。'
            ) from exc
        content_type = r.headers.get('Content-Type', 'unknown')
        raise CNStatsError(
            f'国家统计局接口返回了非 JSON 内容 (HTTP {r.status_code}, Content-Type: {content_type})。'
            f'请检查传入的目录/指标 ID 是否有效。响应内容: {snippet}'
        ) from exc

    if isinstance(payload, dict) and payload.get('success') is False:
        msg = payload.get('message') or payload.get('error') or '未知错误'
        raise CNStatsError(f'国家统计局接口返回失败: {msg}')

    return payload


def query_tree(
    pid='',
    dbcode='hgyd',
    timeout=15,
    verify=True,
    trust_env=False,
    use_cache=True,
    cache_ttl=DEFAULT_TREE_CACHE_TTL,
):
    """查询指定父节点下的子目录列表（默认启用本地缓存）。"""
    db = get_db_info(dbcode)
    norm_pid = pid or ''
    should_write_cache = (verify is not False) and cache_ttl is not None and cache_ttl > 0
    cache_path = None
    if should_write_cache:
        try:
            cache_path = _tree_cache_path(db['code'])
        except (RuntimeError, OSError):
            should_write_cache = False
    should_read_cache = bool(use_cache) and should_write_cache

    if should_read_cache:
        with _cache_lock:
            cache_data = _load_tree_cache(cache_path)
            entry = cache_data['nodes'].get(norm_pid)
        if isinstance(entry, dict):
            ts = entry.get('ts')
            data = entry.get('data')
            if (
                isinstance(ts, (int, float))
                and isinstance(data, list)
                and (time.time() - ts) < cache_ttl
            ):
                return data

    payload = request_json(
        'GET',
        'new/queryIndexTreeAsync',
        params={'pid': norm_pid, 'code': db['code']},
        timeout=timeout,
        verify=verify,
        trust_env=trust_env,
    )
    data = payload.get('data') or []

    if should_write_cache and isinstance(data, list):
        with _cache_lock:
            cache_data = _load_tree_cache(cache_path)
            if data:
                cache_data['nodes'][norm_pid] = {
                    'ts': time.time(),
                    'data': data,
                }
                _save_tree_cache(cache_path, cache_data)
            elif norm_pid in cache_data['nodes']:
                del cache_data['nodes'][norm_pid]
                _save_tree_cache(cache_path, cache_data)

    return data


def query_indicators(cid, name='', dt='', timeout=15, verify=True, trust_env=False):
    """查询叶子目录 cid 下的指标列表。"""
    if not cid:
        raise CNStatsError('查询指标列表需要提供有效的目录 ID (cid)。')
    payload = request_json(
        'GET',
        'new/queryIndicatorsByCid',
        params={'cid': cid, 'dt': dt, 'name': name},
        timeout=timeout,
        verify=verify,
        trust_env=trust_env,
    )
    data = payload.get('data') or {}
    return data.get('list') or []


def query_es_data(
    cid,
    indicator_ids=None,
    dts=None,
    das=None,
    dbcode='hgyd',
    root_id=None,
    da_catalog_id='',
    show_type='1',
    timeout=15,
    verify=True,
    trust_env=False,
):
    """调用新版 /stream/esData 接口获取统计数据。"""
    if not cid:
        raise CNStatsError('查询数据需要提供有效的叶子目录 ID (cid)。')
    db = get_db_info(dbcode)
    body = {
        'cid': cid,
        'indicatorIds': list(indicator_ids) if indicator_ids else [],
        'daCatalogId': da_catalog_id,
        'das': das if das is not None else [{'text': '全国', 'value': '000000000000'}],
        'showType': show_type,
        'dts': list(dts) if dts else [],
        'rootId': root_id or db['root_id'],
    }
    payload = request_json(
        'POST',
        'stream/esData',
        json_body=body,
        timeout=timeout,
        verify=verify,
        trust_env=trust_env,
    )
    return payload.get('data') or []


def easyquery(*args, **kwargs):
    """旧版 easyquery.htm 接口已由国家统计局停用。"""
    raise CNStatsError(
        '国家统计局已停用旧版 easyquery.htm 接口并迁移至 /dg/website/publicrelease/web/external。'
        '请改用 stats()、query_tree()、query_indicators() 或 query_es_data()。'
    )
