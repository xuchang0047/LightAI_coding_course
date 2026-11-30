# oncall-digest

把值班期间的告警记录整理成一份 Markdown 日报：谁被呼叫了多少次、响应多久、哪个时段最忙。

当前版本：**v1.3.0**

## 快速开始

```bash
pip install -r requirements.txt

# 告警从 SNS 订阅落库，配好凭据就能直接查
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
python oncall.py --day 2026-08-17                    # 只看某一天
python oncall.py --day 2026-08-17 --team 交易组       # 只看某个组（交易组 / 基础架构组）
python oncall.py --day 2026-08-17 --team 交易组 --wecom   # 输出企业微信机器人卡片
```

`--wecom` 等价于 `--format wecom`，输出一段 JSON，可直接推给群机器人：

```bash
python oncall.py --day 2026-08-17 --team 交易组 --wecom \
  | curl -s -H 'Content-Type: application/json' \
         -d @- 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=<KEY>'
```

卡片里除了呼叫次数，还带每个人的**平均响应时长**（触发→认领）和**平均处理时长**（触发→关闭）。

## 跑测试

```bash
python -m pytest -q
```

## 目录

```
oncall_digest/
  load.py        读告警记录（离线时读 sample_data，可按天 / 按组过滤）
  aggregate.py   统计
  format.py      渲染 Markdown 日报 / 企业微信卡片
  cli.py         命令行入口
tests/
sample_data/
```

## 已知问题

见 Issue 列表。#12（最忙时段显示成日期、按组统计、企业微信卡片）已修复。