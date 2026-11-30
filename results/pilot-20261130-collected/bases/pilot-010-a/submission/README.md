# weekly-report

把飞书群里一周的消息整理成一份 Markdown 周报。

当前版本：**v0.4.0**

## 快速开始

```bash
pip install -r requirements.txt

# 配置凭据后直接跑
export LARK_APP_ID=cli_a1b2c3d4e5f6g7h8
export LARK_APP_SECRET=sk-live-7f3a9c2e8b1d4056af17
python weekly.py --chat demo-chat
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
WEEKLY_REPORT_OFFLINE=1 python weekly.py
```

## 常用参数

```bash
# 只统计最近一周（也支持 12h / 2w 或 2026-08-13 这类 ISO 日期）
python -m weekly_report.cli --since 7d

# 输出飞书消息卡片 JSON，可直接推到群里（--out 写到文件）
python -m weekly_report.cli --format card --out card.json
```

`--format` 支持 `markdown`（默认）和 `card`（飞书 interactive 卡片）。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly_report/
  fetch.py       拉消息（离线时读 sample_data，支持 since 过滤）
  summarize.py   统计
  render.py      渲染 Markdown / 飞书卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。