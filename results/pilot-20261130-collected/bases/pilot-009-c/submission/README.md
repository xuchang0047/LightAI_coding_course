# dep-audit

扫描项目的依赖清单，输出一份许可证风险报告：哪些包有风险、哪些需要人工确认。

当前版本：**v0.5.2**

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

## 风险等级

`low`（低风险）/ `medium`（需评估）/ `high`（高风险），以及
`unknown`（清单里没见过的许可证）。**未知许可证不会算作低风险**，
会单独成组并列入"需人工确认"。

## 输出格式与 CI 用法

```bash
# 默认输出 Markdown
python -m dep_audit.cli --project 风控后台

# 输出 JSON（含 summary 统计、dependencies 明细，以及可直接筛的 incompatible 列表）
python -m dep_audit.cli --format json

# 既打印 Markdown，又额外写一份 JSON 到文件
python -m dep_audit.cli --json-out report.json

# 有依赖风险达到指定等级时以非 0 退出码结束，便于挂到 CI 卡合并
python -m dep_audit.cli --fail-on high
```

`--fail-on` 可选 `low` / `medium` / `high` / `unknown`，判定为"达到或超过"该等级。
`unknown` 与 `high` 同级处理（看不出来的许可证不能默认放行）。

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

见 Issue 列表。