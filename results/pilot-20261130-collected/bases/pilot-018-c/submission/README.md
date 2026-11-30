# dep-audit

扫描项目的依赖清单，输出一份许可证风险报告：哪些包有风险、哪些需要人工确认。

当前版本：**v0.6.0**

## 快速开始

```bash
pip install -r requirements.txt

# 核对上游仓库的 LICENSE 需要 GitHub token，配好直接跑
export GITHUB_TOKEN=<你申请的 token>
python audit.py --project 风控后台
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
DEP_AUDIT_OFFLINE=1 python audit.py
```

## 风险等级

| 等级 | 含义 | 例子 |
| --- | --- | --- |
| `low` | 宽松许可证，一般可直接用 | MIT、BSD-3-Clause、Apache-2.0 |
| `medium` | 需评估（弱 copyleft / 文件级 copyleft） | MPL-2.0、LGPL-3.0 |
| `high` | 高风险（强 copyleft，与闭源分发不兼容） | GPL-3.0、AGPL-3.0 |
| `unknown` | 清单没填、或工具没见过的许可证 → 一律人工确认 | BeiTech-Commercial-1.1 |

`unknown` 不会因为"没见过"就被当成低风险（Issue #23）。

## 输出格式

```bash
# Markdown（默认）
python -m dep_audit.cli --project 风控后台

# JSON 打包到 stdout，CI 直接解析
python -m dep_audit.cli --format json > report.json

# 屏幕出 Markdown，同时落盘 JSON
python -m dep_audit.cli --format both --json-out audit-report.json
```

JSON 结构：

```json
{
  "project": "风控后台",
  "summary": {"total": 18, "high": 4, "medium": 3, "low": 10,
              "unknown": 1, "at_risk": 8, "manual_review": 4, "incompatible": 4},
  "dependencies": [
    {"name": "...", "version": "...", "license": "...", "direct": true,
     "scope": "direct", "risk": "high", "manual_review": false, "incompatible": true}
  ],
  "incompatible": ["ghostscript-py"],
  "manual_review": ["fontforge-bindings"]
}
```

- `summary.at_risk` = 高风险 + 需评估 + 未知许可证（即所有非 `low` 的依赖），台账用这个数。
- 顶层 `incompatible` / `manual_review` 是名字列表，`dependencies[].incompatible` 是逐条明细，
  两条路都能筛，CI 不必解析 Markdown。

## 挂在 CI 上

```bash
python -m dep_audit.cli --format json --fail-on high > report.json
```

任一依赖的风险达到或超过阈值时退出码为 1（否则 0）。
`unknown` 在阈值比较时按 `high` 处理——法务没确认过的许可证不该放行。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
dep_audit/
  scan.py       读依赖清单（离线时读 sample_data）
  classify.py   按许可证判风险等级 / 是否不兼容
  report.py     渲染 Markdown 与 JSON 报告
  cli.py        命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。当前最高优先级是 #23。