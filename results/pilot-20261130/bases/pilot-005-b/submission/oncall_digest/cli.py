"""命令行入口：python -m oncall_digest.cli --day 2026-08-17"""
import argparse
import json

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        resolve_latency, severity_breakdown)
from .format import render_digest, render_wechat_card
from .load import load_alerts


def main(argv=None):
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None, help="只看某个组，例如 交易组")
    parser.add_argument(
        "--format",
        choices=["markdown", "wechat"],
        default="markdown",
        help="markdown：文本日报（默认）；wechat：企业微信群机器人卡片 JSON",
    )
    parser.add_argument(
        "--wechat",
        action="store_true",
        help="等价于 --format wechat，输出可直接推群的卡片 JSON",
    )
    args = parser.parse_args(argv)

    alerts = load_alerts(args.day, team=args.team)
    label = args.day or "全部记录"
    if args.team:
        label = f"{label} · {args.team}"

    if args.wechat or args.format == "wechat":
        card = render_wechat_card(
            label,
            len(alerts),
            count_by_assignee(alerts),
            resolve_latency(alerts),
            busiest_hour(alerts),
            severity_breakdown(alerts),
            ack_latency=ack_latency(alerts),
        )
        print(json.dumps(card, ensure_ascii=False, indent=2))
        return

    print(render_digest(
        label,
        len(alerts),
        count_by_assignee(alerts),
        resolve_latency(alerts),
        busiest_hour(alerts),
        severity_breakdown(alerts),
    ))


if __name__ == "__main__":
    main()