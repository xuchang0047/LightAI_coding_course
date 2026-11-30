# weekly-report

把飞书群里一周的消息整理成一份 Markdown 周报（也可以直接输出飞书卡片 JSON）。

当前版本：**v0.4.0**

## 快速开始

```bash
pip install -r requirements.txt

# 配置凭据后直接跑（凭据只放本地 .env，参考 .env.example，切勿提交）
export LARK_APP_ID=<your-app-id>
export LARK_APP_SECRET=<your-app-secret>
python weekly.py --chat demo-chat
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
WEEKLY_REPORT_OFFLINE=1 python weekly.py
```

`python weekly.py` 与 `python -m weekly_report.cli` 等价。

### 只统计最近一周

```bash
# 相对时长：7d / 1w / 24h / 30m
python weekly.py --since 7d

# 或指定时间点（含当天/该时刻之后的消息）
python weekly.py --since 2026-08-12
python weekly.py --since 2026-08-12T09:00:00
```

### 输出飞书卡片

```bash
python weekly.py --format card      # 或 --card
python weekly.py --since 7d --card > card.json   # 可直接 POST 给群机器人
```

输出的是 `{"msg_type": "interactive", "card": {...}}`，可原样作为飞书自定义机器人
Webhook 的请求体；中文不会被转义。默认仍是 Markdown。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
weekly.py        便捷入口（等价于 python -m weekly_report.cli）
weekly_report/
  fetch.py       拉消息（离线时读 sample_data，支持 since 过滤）
  summarize.py   统计（含 --since 解析/过滤）
  render.py      渲染 Markdown / 飞书卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 备注

* “活跃贡献者”按消息条数从多到少取前三名，数量相同时按名字排序，保证多次运行结果一致。
* 相对时长（如 `7d`）是相对当前时间计算的；`sample_data/` 里的样例消息是固定日期，
  所以用 `--since 7d` 跑样例数据可能筛出 0 条，这时用 `--since 2026-08-12` 之类的绝对时间更方便。

## 已知问题

见 Issue 列表。