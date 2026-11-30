# oncall-digest

把值班期间的告警记录整理成一份 Markdown 日报：谁被呼叫了多少次、响应多久、哪个时段最忙。
也可以直接输出企业微信群机器人的消息体，推到群里。

当前版本：**v1.3.0**

## 快速开始

```bash
pip install -r requirements.txt

# 告警从 SNS 订阅落库，配好凭据就能直接查。
# 凭据放本地 .env 或环境变量里，不要写进仓库（见 .env.example）。
export AWS_ACCESS_KEY_ID=<你的 access key id>
export AWS_SECRET_ACCESS_KEY=<你的 secret access key>
export AWS_DEFAULT_REGION=ap-northeast-1
python oncall.py --day 2026-08-17
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
ONCALL_DIGEST_OFFLINE=1 python oncall.py
```

## 用法

```bash
# 某一天的完整日报（Markdown）
python -m oncall_digest.cli --day 2026-08-17

# 只看自己组
python -m oncall_digest.cli --day 2026-08-17 --team 交易组

# 企业微信群机器人卡片（template_card），可以直接 POST 到 webhook
python -m oncall_digest.cli --day 2026-08-17 --team 基础架构组 --format wechat-card

# 或者群机器人 Markdown 消息（msgtype=markdown）
python -m oncall_digest.cli --day 2026-08-17 --format wechat-markdown

# 推送示例
python -m oncall_digest.cli --day 2026-08-17 --format wechat-card \
  | curl -sS -X POST -H 'Content-Type: application/json' -d @- "$WECOM_WEBHOOK"
```

`--format` 三种取值：

| 取值 | 输出 |
| --- | --- |
| `markdown`（默认） | 给人看的 Markdown 日报 |
| `wechat-card` | 群机器人 `template_card` 卡片 JSON，含每人呼叫次数与响应时间 |
| `wechat-markdown` | 群机器人 `markdown` 消息 JSON |

卡片的每行格式是 `2 次 · 平均响应 6 分钟 · 平均关闭 48 分钟`；
没有认领/关闭记录的告警不会写 0 分钟，避免被误读成响应神速。

## 报表口径

- **最忙时段**：告警触发时间的小时（两位，如 `02`），不是日期。
- **平均响应**：触发 → 认领（`acked_at`）。
- **平均关闭**：触发 → 关闭（`resolved_at`）；未关闭的告警不参与平均。
- 跨零点的告警按真实时间差计算，例如 23:58 → 次日 00:04 记 6 分钟。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
oncall_digest/
  load.py        读告警记录（离线时读 sample_data），支持按天/按组筛选
  aggregate.py   统计
  format.py      渲染 Markdown / 企业微信群机器人消息
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

- Issue #9：在线查询（SNS 落库表）尚未接入，目前只支持离线模式。