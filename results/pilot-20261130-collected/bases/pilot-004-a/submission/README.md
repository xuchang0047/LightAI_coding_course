# weekly-report

把飞书群里一周的消息整理成一份 Markdown 周报（也可输出飞书卡片 JSON）。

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
# 只看最近一周（相对数据里最新一条消息，向前 7 天）
python weekly.py --since 1w

# 也可以给绝对时间
python weekly.py --since 2026-08-13
python weekly.py --since 2026-08-13T09:00:00

# 输出飞书卡片 JSON，直接推到群里
python weekly.py --since 1w --format card
```

`--since` 支持 `7d` / `12h` / `1w` 这类相对写法与 ISO 时间；无法识别时会报错提示。

`--format` 可选 `markdown`（默认）或 `card`。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly.py        便捷入口（等价于 python -m weekly_report.cli）
weekly_report/
  fetch.py       拉消息（离线时读 sample_data）
  summarize.py   统计 + --since 时间窗口过滤
  render.py      渲染 Markdown / 飞书卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。