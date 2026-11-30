# weekly-report

把飞书群里一周的消息整理成一份周报。

当前版本：**v0.3.1**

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

只统计最近一周，并输出可直接推到群里的飞书卡片（JSON）：

```bash
python -m weekly_report.cli --chat demo-chat --since 7d
```

`--since` 支持 `2026-08-13` 这类 ISO 日期，也支持 `7d` / `24h` / `30m` 的相对时间。
想拿旧版 Markdown 就加 `--format markdown`。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly_report/
  fetch.py       拉消息（离线时读 sample_data）
  summarize.py   统计
  render.py      渲染（Markdown / 飞书卡片）
  cli.py         命令行入口
tests/
sample_data/
```