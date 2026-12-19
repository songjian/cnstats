# Changelog

## [0.4.0] - 2026-12-19

### Added
- **可选只读 MCP Server (`cn-stats[mcp]`)**：新增 `cnstats-mcp` 入口（约束 `mcp>=1.2.0,<2`），暴露 `search_catalog`、`get_tree`、`get_indicators`、`list_regions`、`query_stats` 5 个只读工具；未安装 `mcp` 依赖不影响默认安装与导入。
- **常用指标别名**：内置 `m2`/`money`、`cpi`、`ppi`、`pmi`、`retail`、`industry`、`gdp`、`fs_cpi`、`cs_cpi` 共 10 个实测别名，支持 `stats()`、CLI 与 MCP 直接查询，新增 `--list-aliases` 与 `ALIASES`/`resolve_alias`/`list_aliases`。
- **瞬时错误退避重试**：`request_json()` 对 `Timeout`/`ConnectionError`（排除 `SSLError`）及 HTTP `429`/`500`/`502`/`503`/`504` 自动指数退避重试，并尊重 `Retry-After`（超过 10s 时停止重试）。
- **`ruff` 与 CI 集成**：在 `pyproject.toml` 和 `.github/workflows/test.yml` 加入 `ruff check cnstats tests`。
- **Coding Agent 指南**：新增 `SKILL.md` 说明推荐的命令行查询与 JSON 输出工作流。

### Fixed
- **别名数据库优先级**：CLI `_resolve_dbcode()` 优先采用别名对应的数据库（如 `cs_cpi` -> `csyd`、`gdp` -> `hgjd`），再按 `regcode` 推断；显式 `--dbcode` 仍最高优先。

## [0.3.1] - 2026-12-19

### Fixed
- **多地区批量查询修复**：实测发现国家统计局新版接口 `showType='1'` 仅返回 `das[0]`（第一个地区），而 `showType='2'` 返回全部地区但仅限单期。`stats()` 现对**单期多地区**使用 `showType='2'` 一次拉取全部地区（支持 31 省 / 36 城 / 港澳台 3 地区），对**多期/区间/默认最近期多地区**按地区逐个请求 `showType='1'` 并复用 `Session`。
- **港澳台地区名称对齐**：`GAT_REGIONS` 名称对齐官方接口返回的 `中国台湾`、`中国香港`、`中国澳门`，并兼容 `香港`、`中国香港`、`香港特别行政区`、`台湾省` 等写法。

### Added
- **真实 VCR 回归测试**：新增 `test_stats_gatnd_all_regions`、`test_stats_fsyd_multi_region`、`test_stats_fsyd_all_31_provinces`、`test_stats_fsyd_multi_region_range` 及对应 cassette。

## [0.3.0] - 2026-12-19

### Added
- **目录树本地缓存**：`query_tree()` 默认启用按数字库号归档的本地 JSON 缓存（默认 TTL 7 天，遵守 `XDG_CACHE_HOME`），支持原子写入、损坏降级、无 `HOME` 环境兜底、内存签名缓存避免递归遍历重复反序列化；新增 `clear_tree_cache()` 与 CLI `--no-cache` 参数。
- **`requests.Session` 复用**：新增 `get_session()` 与 `close_sessions()`，按 `(trust_env, verify)` 隔离连接池以兼顾复用与 TLS 校验安全。
- **多地区批量查询**：`stats()` 的 `regcode` 支持列表、逗号分隔字符串（自动去重保序）及 `'all'`（仅限分省/城市/港澳台数据库，宏观数据库显式报错）。
- **CLI 格式化与导出**：新增 `--format {table,csv,json}` 与 `-o/--output PATH`（适用于数据查询、`--tree`、`--search`、`--indicators` 和 `--list-regcode`），空结果也保留一致的结构化输出与地区表头。

### Fixed
- **补全港澳台地区代码**：`regcode.get_reg()` 支持 `gatyd`/`gatnd`/`9`/`10`（台湾省 `710000`、香港特别行政区 `810000`、澳门特别行政区 `820000`），并修复 `is_province_code()` 与 CLI 数据库推断（全地区联合判断，跨库冲突直接报错）。
- **空后缀误匹配**：修复 `normalize_regcode()` 输入 `"省"`/`"市"` 时静默匹配到北京市的问题。
- **缓存一致性与安全**：`verify=False` 不读写持久化缓存；强制刷新返回空列表时移除已有旧缓存项。

## [0.2.0] - 2026-12-17

### Changed (Breaking)
- **迁移至国家统计局新版 API**：由于国家统计局停用旧版 `easyquery.htm` 接口（返回 `HTTP 403 UrlACL`），底层已全面迁移至新版公开接口 `/dg/website/publicrelease/web/external`（`queryIndexTreeAsync`、`queryIndicatorsByCid`、`stream/esData`），默认开启 HTTPS 证书校验（`verify=True`）。
- **UUID 目录/指标体系**：`stats()` 改用新版 32 位叶子目录 UUID (`cid`) 作为入口，并支持通过 `indicator_ids` 过滤指定指标；传入旧版 `A0D01` 等代码时给出清晰迁移提示。
- **Python 与依赖升级**：最低 Python 版本调整为 `>=3.10`，移除 `urllib3<2.0.0` 版本限制并升级 `uv.lock` 全部依赖（消除旧版 `urllib3` 等安全漏洞）。

### Added
- **目录关键词搜索与指标查询**：新增 `search()`、`get_indicators()` 以及 CLI `--search`、`--indicators`、`--indicator`、`--depth` 参数。
- **智能日期与地区标准化**：支持月度/季度/年度日期自动转换（如 `202601-202606`、`2025Q1-2025Q4`、`2026`），地区参数支持 6 位代码、12 位代码和中文地名（如 `北京`、`青岛`）。
- **新增港澳台数据库**：支持 `gatyd`（港澳台月度）和 `gatnd`（港澳台年度），并支持传入新版数字编号 `1..10`。
- **安全验证检测**：对服务端频率限制/JS 验证页给出明确的 `CNStatsError` 中文提示。

## [0.1.4] - 2026-12-17

### Fixed
- **CLI `--dbcode` 被覆盖**：仅在未显式传入 `--dbcode` 时才根据 `--regcode` 自动推断数据库代码，修复分省/城市年度及季度查询无法生效的问题。
- **地区解析健壮性**：`regcode.get_reg()` 改为按 `wdcode == 'reg'` 动态查找地区节点，非 200 响应时返回空列表而非 `None`。
- **HTTP 错误处理**：`common.easyquery()` 新增 `CNStatsError`，对 HTTP 403（WAF 拦截）、非 2xx 状态码、非 JSON 响应和网络异常提供明确报错；修复可变默认参数并增加 `timeout` 支持。
- **仓库与依赖清理**：删除残留的 `src/cnstats/` 脚手架目录与孤立 VCR cassette，同步 `uv.lock` 版本号。

### Added
- **顶层包导出**：在 `cnstats/__init__.py` 导出 `stats`、`get_reg`、`get_tree`、`easyquery`、`CNStatsError` 和 `__version__`。
- **程序化指标树**：`zbcode.get_tree()` 支持返回节点列表及 `print_tree=False` 参数。
- **单元测试**：新增 `tests/test_unit.py` 并收紧现有测试断言。

## [0.1.3] - 2026-03-03

### Added
- `stats` 函数新增 `as_df=False` 参数，原生支持以 `pandas.DataFrame` 格式返回数据。

## [0.1.2] - 2026-03-03

### Fixed
- **地区过滤失效**：修复了 `stats.py` 未向 API 正确传递 `wds` 参数的问题，该问题曾导致 `--regcode` 参数在实际请求中被忽略。
- **数据列对齐**：重构了数据解析逻辑，根据 API 返回的维度代码（`wdcode`）动态映射列索引，解决了包含地区信息时表头与数据错位的问题。
- **文档修正**：更新了 `README.md` 中过时的时间段指标代码，避免用户在查询 2021 年之后的数据时得到空结果。

### Added
- **地区名称支持**：区域查询结果中新增“地区名称”列（如显示“北京市”、“青岛市”）。
- **增强型 `--tree`**：现在支持通过 `cnstats [指标代码] --tree` 钻取查看子分类，便于在大类下定位特定年份段的指标。

## [0.1.1] - 2026-03-03

### Added
- 迁移项目管理到 `uv`，使用 `pyproject.toml` 替代 `setup.py`。
- 命令行工具支持表格化输出 (使用 `tabulate` 和 `wcwidth`)。
- 增加 `pytest` 测试框架及初步冒烟测试。

## 2025-05-24

- 主分支从 `master` 改为 `main`

## [0.0.9] - 2024-04-11

### Changed

- Removed specific versions for pandas and requests dependencies

## [0.0.8] - 2024-03-26

### Added

- 增加了分省/城市查询功能
