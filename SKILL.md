---
name: cnstats
description: 查询中国国家统计局（data.stats.gov.cn）公开宏观、分省、城市和港澳台统计数据。使用 cn-stats CLI 或 Python API 获取 GDP、CPI、PPI、PMI、M2、社零、工业增加值等指标。
---

# cn-stats 使用指南（Coding Agent）

国家统计局已停用旧版 `easyquery.htm` 和 `A010101` 编码，新版接口使用 **32 位 UUID 目录/指标体系**。切勿猜测旧版编码。

## 推荐工作流（优先 CLI + JSON）

### 1. 优先用常用别名直查

先看内置别名：

```bash
cnstats --list-aliases --format json
```

常见别名（自动匹配对应数据库）：`m2`、`money`、`cpi`、`ppi`、`pmi`、`retail`、`industry`、`gdp`（`hgjd`）、`fs_cpi`（`fsyd`）、`cs_cpi`（`csyd`）。

```bash
cnstats m2 202601 --format json
cnstats gdp 2025Q1-2025Q4 --format json
cnstats fs_cpi 202601 --regcode 北京,上海 --format json
```

### 2. 无别名时：搜目录 → 查指标 → 拉数据

```bash
# 搜索叶子目录 cid（默认启用 7 天本地目录树缓存）
cnstats --search <关键词> --dbcode hgyd --format json

# 查看该叶子目录下的指标 UUID 与单位
cnstats --indicators <cid> --format json

# 查询统计数据并输出结构化 JSON / CSV
cnstats <cid> <日期> --indicator <indicator_uuid> --format json
```

## 常用数据库代码（`--dbcode`）

- 宏观：`hgyd`（月度）、`hgjd`（季度）、`hgnd`（年度）
- 分省：`fsyd`（月度）、`fsjd`（季度）、`fsnd`（年度）
- 主要城市：`csyd`（月度价格）、`csnd`（年度）
- 港澳台：`gatyd`（月度）、`gatnd`（年度，实测可用）

## 参数与注意事项

- **日期格式**：月度 `202601` / `202601-202606` / `2026`；季度 `2025Q1` / `2025Q1-2025Q4` / `2025`；年度 `2024` / `2020-2024`。留空查最近若干期。
- **地区参数**：支持 6/12 位代码、中文名称、逗号分隔多地区（`北京,上海`）以及 `all`（仅分省/城市/港澳台库，宏观库会报错）。
- **导出文件**：支持 `--format {table,csv,json}` 与 `-o/--output PATH`。
- **缓存控制**：目录树默认缓存到 `~/.cache/cnstats/`（遵守 `XDG_CACHE_HOME`），需要强刷时加 `--no-cache`。
- **频率控制**：避免短时间内高频无缓存递归目录树，以免触发国家统计局服务端频率限制 / JS 安全验证。

## MCP 模式（可选）

如果客户端支持 MCP，可直接启动只读 MCP Server：

```bash
uvx --from "cn-stats[mcp]" cnstats-mcp
```

暴露工具：`search_catalog`、`get_tree`、`get_indicators`、`list_regions`、`query_stats`。
