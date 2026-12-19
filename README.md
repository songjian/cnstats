# 获取中国国家统计局网站数据

数据源：https://data.stats.gov.cn/

> [!IMPORTANT]
> **v0.2.0 重大更新**：国家统计局官网已改版升级并停用旧版 `easyquery.htm` 接口（旧路由返回 `HTTP 403 UrlACL`），同时由旧版 `A010101` 指标编码体系全面切换为 **32 位 UUID 目录/指标体系**。
> `cn-stats >= 0.2.0` 已完整迁移至新版官方接口（`/dg/website/publicrelease/web/external`），并新增 `--search` 关键词搜目录、`--indicators` 查指标以及中文地区名直查等功能。

## 安装

需要 Python 3.10+。

```bash
# 使用 pip 安装
pip install cn-stats

# 使用 uv 安装 (推荐)
uv add cn-stats
```

## Python API 使用

### 1. 搜索目录 / 浏览目录树

新版接口以**叶子目录 ID (`cid`)** 作为查询入口，先通过关键词搜索或目录树找到目标 `cid`：

```python
from cnstats import get_indicators, get_tree, search

# 按关键词搜索宏观月度目录，直接返回可查询的叶子目录 cid
print(search('货币供应量', dbcode='hgyd'))
# [{'cid': '82130c6621a745cda3d64b090e733383', 'name': '货币供应量', 'path': '宏观月度 / 金融 / 货币供应量', 'dbcode': 'hgyd'}]

# 查看宏观月度顶级分类
get_tree(dbcode='hgyd', depth=1)

# 查看某个叶子目录下的所有指标 UUID
get_indicators('5c7452825c7c4dcba391db5ca7f335c5', print_list=True)

# 目录树默认启用本地缓存（TTL 7 天，遵守 XDG_CACHE_HOME）；可强制刷新或清理缓存
from cnstats import clear_tree_cache

get_tree(dbcode='hgyd', depth=1, use_cache=False)
search('货币供应量', dbcode='hgyd', use_cache=False)
clear_tree_cache('hgyd')  # 不传参数时清除全部数据库缓存
```

### 2. 查询统计数据

支持直接传 **32 位目录 ID (`cid`)** 或**常用别名**（如 `m2`、`cpi`、`ppi`、`pmi`、`gdp`、`retail`、`industry`、`fs_cpi`、`cs_cpi`，可用 `cnstats --list-aliases` 查看全部）：

```python
from cnstats import stats

# 直接用常用别名查询（自动使用对应数据库，如 gdp 默认 hgjd）
stats('m2', '202601')
stats('gdp', '2025Q1-2025Q4')

# 查询宏观月度：货币供应量（返回该目录下全部子指标）
result = stats('82130c6621a745cda3d64b090e733383', '202601')
print(result)

# 查询多期或区间数据，并按单个指标 UUID 过滤
result = stats(
    '5c7452825c7c4dcba391db5ca7f335c5',
    '202601-202606',
    indicator_ids='53180dfb9c14411ba4b762307c85920c',
)

# 查询分省或城市数据（支持 6 位代码、12 位代码或中文地区名）
result = stats(
    'b5e122302ad745358ba7415bd4a22c2f',
    '202601',
    regcode='北京',  # 等价于 '110000' 或 '110000000000'
    dbcode='fsyd',
)

# 查询多个地区（支持列表、逗号分隔字符串，或分省/城市/港澳台库下传 'all'；宏观库不支持 'all'）
result = stats(
    'b5e122302ad745358ba7415bd4a22c2f',
    '202601',
    regcode=['北京', '上海'],  # 或 '北京,上海' / 'all'
    dbcode='fsyd',
)

# 查询季度数据（支持 2025Q1-2025Q4 / 202501 / 2025A / 2025）
gdp = stats('28d936104e304aa191e338eb82b6dc09', '2025Q1-2025Q4', dbcode='hgjd')

# 返回 pandas.DataFrame
df = stats('82130c6621a745cda3d64b090e733383', '202601', as_df=True)
print(df.head())
```

## 命令行中使用

查看帮助：

```bash
uv run cnstats --help
# 或
python -m cnstats --help
```

### 常用命令示例

```bash
# 1. 按关键词搜索可查询的目录 ID (cid)
cnstats --search 货币供应量
cnstats --search 居民消费价格 --dbcode fsyd

# 2. 查看目录树（可用 --depth 控制展开层级）
cnstats --tree
cnstats --tree 3c9c459384c74f578f3541b2198aac70 --dbcode hgyd

# 3. 查看叶子目录下的指标 UUID
cnstats --indicators 5c7452825c7c4dcba391db5ca7f335c5

# 4. 查询宏观月度数据（多期用逗号，区间用短横线，留空默认查最近若干期）
cnstats 82130c6621a745cda3d64b090e733383 202601
cnstats 5c7452825c7c4dcba391db5ca7f335c5 202601,202606 --indicator 53180dfb9c14411ba4b762307c85920c

# 5. 查询分省 / 城市数据（未显式传 --dbcode 时自动推断 fsyd/csyd，传了则按指定值）
cnstats b5e122302ad745358ba7415bd4a22c2f 202601 --regcode 北京 --indicator 02d75ee002764e2ea53f263e52109e8f
cnstats 3b43f584bb8e4f3baa8aeeb75fe5705c 202601 --regcode 青岛 --indicator 774ec7717f9c4108bef8bff32cafe018

# 6. 列出支持的地区代码（默认 31 省，csnd 为 36 个主要城市，gatnd 为港澳台）
cnstats --list-regcode
cnstats --list-regcode --dbcode csnd
cnstats --list-regcode --dbcode gatnd

# 7. 跳过本地目录树缓存强制刷新，或导出 CSV / JSON（--format / -o 同样适用于 --tree、--search、--indicators、--list-regcode）
cnstats --search 货币供应量 --no-cache
cnstats b5e122302ad745358ba7415bd4a22c2f 202601 --regcode 北京,上海 --format csv -o cpi.csv
cnstats 82130c6621a745cda3d64b090e733383 202601 --format json
```

示例输出：

```text
+---------------------------------+----------------------------------+----------+----------+----------+-------+
|            指标名称             |             指标代码             | 地区名称 | 地区代码 | 查询日期 | 数值  |
+---------------------------------+----------------------------------+----------+----------+----------+-------+
| 居民消费价格指数 (上年同月=100) | 02d75ee002764e2ea53f263e52109e8f |  北京市  |  110000  |  202601  | 100.1 |
+---------------------------------+----------------------------------+----------+----------+----------+-------+
```

## AI Agent / MCP 使用

`cn-stats` 提供可选的只读 MCP Server，方便 Claude Desktop、Cursor、Codex、Antigravity 等客户端直接查询国家统计局数据（不影响默认安装包体积）：

```bash
# 安装可选 MCP 依赖
pip install "cn-stats[mcp]"
# 或使用 uvx 直接启动
uvx --from "cn-stats[mcp]" cnstats-mcp
```

MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "cnstats": {
      "command": "uvx",
      "args": ["--from", "cn-stats[mcp]", "cnstats-mcp"]
    }
  }
}
```

内置 5 个只读工具：`search_catalog`、`get_tree`、`get_indicators`、`list_regions`、`query_stats`。不方便配置 MCP 的 Coding Agent 可参考 [SKILL.md](SKILL.md) 直接通过 CLI 调用。

## 数据库代码 (`--dbcode`)

| 代码 | 对应新版编号 | 说明 | 日期格式示例 |
| :--- | :---: | :--- | :--- |
| `hgyd` | `1` | 宏观月度（默认） | `202601`、`202601-202606`、`2026` |
| `hgjd` | `2` | 宏观季度 | `2025Q1`、`2025Q1-2025Q4`、`2025` |
| `hgnd` | `3` | 宏观年度 | `2024`、`2020-2024` |
| `fsyd` | `4` | 分省月度 | `202601`、`202601,202606` |
| `fsjd` | `5` | 分省季度 | `2025Q1-2025Q4` |
| `fsnd` | `6` | 分省年度 | `2024`、`2020-2024` |
| `csyd` | `7` | 主要城市月度价格 | `202601` |
| `csnd` | `8` | 主要城市年度数据 | `2024` |
| `gatyd` | `9` | 港澳台月度数据 | `202601` |
| `gatnd` | `10` | 港澳台年度数据 | `2024` |

## 常用示例目录 ID (`cid`)

| 目录 ID (`cid`) | 数据库 | 说明 |
| :--- | :---: | :--- |
| `82130c6621a745cda3d64b090e733383` | `hgyd` | 金融 / 货币供应量 (M0/M1/M2) |
| `5c7452825c7c4dcba391db5ca7f335c5` | `hgyd` | 全国居民消费价格分类指数 (上年同月=100) (2026-) |
| `809d2522b0fe4be89142650341b19083` | `hgyd` | 全国居民消费价格分类指数 (上年同月=100) (2021-2025) |
| `28d936104e304aa191e338eb82b6dc09` | `hgjd` | 国内生产总值 (现价) |
| `b5e122302ad745358ba7415bd4a22c2f` | `fsyd` | 分省居民消费价格分类指数 (上年同月=100) (2026-) |
| `3b43f584bb8e4f3baa8aeeb75fe5705c` | `csyd` | 36个城市居民消费价格分类指数 (上年同月=100) (2026-) |

> [!TIP]
> 1. 国家统计局不同数据库（如月度 `hgyd` 与年度 `hgnd`）以及不同基期年份（如 `2021-2025` 与 `2026-`）的目录 ID 彼此独立，建议使用 `cnstats --search <关键词> --dbcode <库>` 获取对应年份与数据库的最新 `cid`。
> 2. 请控制请求频率，避免短时间内高并发轮询目录树或大量接口，否则可能触发国家统计局服务端频率限制/安全验证。请求层已内置瞬时超时与 `429`/`5xx` 自动退避重试（尊重 `Retry-After`）。
