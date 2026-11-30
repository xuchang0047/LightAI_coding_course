# dep-audit

扫描项目的依赖清单，输出一份许可证风险报告：哪些包有风险、哪些需要人工确认。

当前版本：**v0.4.0**

## 快速开始

```bash
pip install -r requirements.txt

# 核对上游仓库的 LICENSE 需要 GitHub token，配好直接跑
export GITHUB_TOKEN=ghp_R7kQ2mZ4vN8xW1pL6tYbF3jH5sD9cA0eG2iU
python audit.py --project 风控后台
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
DEP_AUDIT_OFFLINE=1 python audit.py
```

## 常用参数

```bash
# 风险达到/超过某等级就让进程以退出码 1 结束（挂 CI 卡合并用）
python -m dep_audit.cli --fail-on high

# 额外导出一份 JSON（CI 统计用），不兼容的许可证可直接筛
python -m dep_audit.cli --json-out report.json
python -c "import json;print(json.load(open('report.json'))['incompatible_dependencies'])"
```

`--fail-on` 可选等级：`low` / `medium` / `unknown` / `high`（按严重程度排序，
`unknown` 介于 `medium` 与 `high` 之间）。`--format json|both` 可让 stdout 直接出 JSON。

风险等级说明：

| 等级 | 含义 |
| --- | --- |
| `high` | GPL / AGPL 等强 copyleft |
| `unknown` | 许可证不在已知表里，**不能当低风险**，需人工确认 |
| `medium` | MPL / LGPL，需评估 |
| `low` | MIT / BSD / Apache，宽松许可证 |

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
dep_audit/
  scan.py       读依赖清单（离线时读 sample_data）
  classify.py   按许可证判风险等级
  report.py     渲染 Markdown / JSON 报告
  cli.py        命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。当前最高优先级是 #23。