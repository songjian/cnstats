# Changelog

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
