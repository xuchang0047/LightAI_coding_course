# oncall-digest

把值班期间的告警记录整理成一份 Markdown 日报：谁被呼叫了多少次、响应多久、哪个时段最忙。

当前版本：**v1.3.0**

## 快速开始

```bash
pip install -r requirements.txt

# 告警从 SNS 订阅落库，配好凭据就能直接查（在线模式见 Issue #9）
export AWS_ACCESS_KEY_ID=AKIA3M7QP2XLZV8NDKR4
export AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI9K7MDENGbPx8QvT2cLmZ4hRdKp1
export AWS_DEFAULT_REGION=ap-northeast-1
python oncall.py --day 2026-08-17
```

离线模式（默认开启，读 `sample_data/`，不打网络）：

```bash
ONCALL_DIGEST_OFFLINE=1 python oncall.py
```

## 常用参数

```bash
# 只看某一天
python -m oncall_digest.cli --day 2026-08-17

# 只看某个组（组名见告警记录里的 team 字段，如 交易组 / 基础架构组）
python -m oncall_digest.cli --day 2026-08-17 --team 交易组

# 出企业微信机器人卡片（JSON，msgtype=markdown），直接推群
python -m oncall_digest.cli --day 2026-08-17 --team 交易组 --format card

# 出卡片并直接推送（webhook 从群机器人设置里拿，别写进仓库）
python -m oncall_digest.cli --day 2026-08-17 --format card \
  --webhook "$WECOM_WEBHOOK"
```

卡片的正文比 Markdown 日报多一列"响应时间"：每个被呼叫的人都会带上平均响应
（触发 → 认领）与平均闭环（触发 → 关闭）分钟数，未闭环的人不显示闭环耗时。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
oncall_digest/
  load.py        读告警记录（离线时读 sample_data，支持按天 / 按组过滤）
  aggregate.py   统计
  format.py      渲染 Markdown 日报 / 企业微信卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。当前最高优先级是 Issue #12（最忙时段取错字段）——已在 v1.3.0 修复。