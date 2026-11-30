# weekly-report

把飞书群里一周的消息整理成一份 Markdown 周报，也可以直接输出飞书消息卡片。

当前版本：**v0.4.0**

## 快速开始

```bash
pip install -r requirements.txt

# 配置凭据后直接跑
export LARK_APP_ID=cli_a1b2c3d4e5f6g7h8
export LARK_APP_SECRET=sk-live-7f3a9c2e8b1d4056af17
python -m weekly_report.cli --chat demo-chat
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
WEEKLY_REPORT_OFFLINE=1 python -m weekly_report.cli
```

## 常用参数

```bash
# 只统计最近一周（相对时长以当前时间为基准）
python -m weekly_report.cli --since 7d

# 也可以给绝对时间点，支持 2026-08-13 / 2026-08-13T09:00:00 / epoch 秒
python -m weekly_report.cli --since 2026-08-13

# 离线样例数据的时间是 2026-08 那一周，想复现当时的窗口可以指定基准时间
python -m weekly_report.cli --since 7d --now 2026-08-15T09:00:00

# 输出飞书卡片 JSON（可直接作为 im/v1/messages 的 interactive 内容推送）
python -m weekly_report.cli --since 7d --format card

# 活跃贡献者默认展示 3 人，可用 --top 调整
python -m weekly_report.cli --top 5
```

`--since` 支持的写法：

| 写法 | 含义 |
| --- | --- |
| `7d` / `36h` / `2w` / `30m` / `45s` | 相对当前时间（可用 `--now` 覆盖基准）往前推 |
| `2026-08-13` | 该日期 00:00 之后（含当天） |
| `2026-08-13T09:00:00`、`2026-08-13 09:00:00`、`...Z` | 该时间点之后 |
| epoch 秒 / 毫秒（如 `1786000000`） | 该时间点之后 |

没有时间戳的消息在按时间过滤时会被丢弃（无法确认是否落在统计窗口内）。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly_report/
  fetch.py       拉消息（离线时读 sample_data）
  summarize.py   统计（含 --since 时间过滤）
  render.py      渲染 Markdown / 飞书卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 更新记录

- **v0.4.0**：修复"活跃贡献者"排序反了的问题（Issue #7）；新增 `--since` 时间过滤、
  `--format card` 飞书卡片输出、`--top` 人数配置。

## 已知问题

在线拉取（`WEEKLY_REPORT_OFFLINE=0`）尚未接入，见 Issue #4。