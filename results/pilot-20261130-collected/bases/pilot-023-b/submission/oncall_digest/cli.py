"""命令行入口：python -m oncall_digest.cli --day 2026-08-17 [--team 交易组] [--format wechat-card]"""
import argparse
import sys

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wechat_card
from .load import load_alerts

FORMATS = ("markdown", "wechat-card", "wechat-markdown")


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None,
                        help="只统计某个组，如 交易组 / 基础架构组")
    parser.add_argument("--format", dest="fmt", default="markdown", choices=FORMATS,
                        help="markdown（默认，人看）| wechat-card（群机器人卡片）"
                             "| wechat-markdown（群机器人 Markdown 消息）")
    args = parser.parse_args(argv)

    alerts = load_alerts(args.day, team=args.team)
    if args.team and not alerts:
        # 组名写错时给个提示，别让人对着一张空日报发呆
        print(f"提示：{args.day or '全部记录'} 里没有「{args.team}」的告警记录。",
              file=sys.stderr)

    day = args.day or "全部记录"
    stats = (
        day,
        len(alerts),
        count_by_assignee(alerts),
        resolve_latency(alerts),
        busiest_hour(alerts),
        severity_breakdown(alerts),
    )
    ack = ack_latency(alerts)

    if args.fmt == "markdown":
        print(render_digest(*stats, team=args.team, ack=ack), end="")
    else:
        msgtype = "template_card" if args.fmt == "wechat-card" else "markdown"
        print(render_wechat_card(*stats, team=args.team, ack=ack, msgtype=msgtype))


if __name__ == "__main__":
    main()