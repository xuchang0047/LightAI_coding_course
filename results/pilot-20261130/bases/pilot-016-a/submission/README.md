# weekly-report

把飞书群里一周的消息整理成一份 Markdown 周报（或直接推群的飞书卡片）。

当前版本：**v0.4.0**

## 快速开始

```bash
pip install -r requirements.txt

# 配置凭据后直接跑（凭据不要写进仓库，见 .env.example）
export LARK_APP_ID=<your-app-id>
export LARK_APP_SECRET=<your-app-secret>
python -m weekly_report.cli --chat demo-chat
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
WEEKLY_REPORT_OFFLINE=1 python -m weekly_report.cli
```

## 用法

```bash
# 默认：Markdown，全部消息
python -m weekly_report.cli --chat demo-chat --name 研发一组

# 只统计最近一段时间：--since 支持绝对时间和相对时间
python -m weekly_report.cli --since 2026-08-11
python -m weekly_report.cli --since 2026-08-14T09:00:00
python -m weekly_report.cli --since 7d       # 最近 7 天（d=天 / w=周 / h=小时）

# 输出飞书 interactive 卡片 JSON，可直接作为消息体推送
python -m weekly_report.cli --since 7d --format card > card.json
```

`--since` 为闭区间（时间点本身的消息会算进去）；无法解析的取值会以参数错误退出（退出码 2）。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly_report/
  fetch.py       拉消息（离线时读 sample_data，支持 since 过滤）
  summarize.py   统计、--since 解析与过滤
  render.py      渲染 Markdown / 飞书卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。