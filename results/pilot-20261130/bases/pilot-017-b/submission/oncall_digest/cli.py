"""命令行入口：python -m oncall_digest.cli --day 2026-08-17 [--team 交易组] [--format card]"""
import argparse
import json
import sys
import urllib.error
import urllib.request

from .aggregate import (ack_latency, busiest_hour, count_by_assignee,
                        filter_by_team, resolve_latency, severity_breakdown)
from .format import dumps_card, render_card, render_digest
from .load import load_alerts


def _stats(alerts):
    """一份统计结果，两种输出格式共用。"""
    return {
        "total": len(alerts),
        "calls": count_by_assignee(alerts),
        "latency": resolve_latency(alerts),
        "busiest": busiest_hour(alerts),
        "severities": severity_breakdown(alerts),
        "ack": ack_latency(alerts),
    }


def _push(webhook, body):
    """把卡片推给企业微信群机器人。"""
    request = urllib.request.Request(
        webhook,
        data=body.encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as resp:
        return resp.read().decode("utf-8", "replace")


def build_parser():
    parser = argparse.ArgumentParser(description="生成值班日报")
    parser.add_argument("--day", default=None, help="只看某一天，格式 2026-08-17")
    parser.add_argument("--team", default=None, help="只统计某个组，例如 交易组")
    parser.add_argument(
        "--format",
        choices=("markdown", "card"),
        default="markdown",
        help="markdown（默认，本地看）或 card（企业微信机器人卡片 JSON）",
    )
    parser.add_argument("--webhook", default=None, help="企业微信群机器人 webhook，给了就直接推群")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    alerts = filter_by_team(load_alerts(args.day), args.team)
    if args.team and not alerts:
        print(f"注意：{args.team} 在所选范围内没有告警记录", file=sys.stderr)

    stats = _stats(alerts)
    title = args.day or "全部记录"
    if args.team:
        title = f"{title} · {args.team}"

    if args.format == "card":
        card = render_card(title, stats["total"], stats["calls"], stats["latency"],
                           stats["busiest"], stats["severities"], ack=stats["ack"])
        body = dumps_card(card)
        print(body)
    else:
        print(render_digest(title, stats["total"], stats["calls"], stats["latency"],
                            stats["busiest"], stats["severities"]))

    if args.webhook:
        # 推群只推卡片，Markdown 日报是给人看的中间产物
        card = render_card(title, stats["total"], stats["calls"], stats["latency"],
                           stats["busiest"], stats["severities"], ack=stats["ack"])
        try:
            result = _push(args.webhook, dumps_card(card))
        except (urllib.error.URLError, OSError) as exc:
            print(f"推送失败：{exc}", file=sys.stderr)
            return 1
        # 企业微信成功时返回 {"errcode":0,"errmsg":"ok"}
        try:
            payload = json.loads(result)
        except ValueError:
            payload = {}
        if payload.get("errcode", 0) != 0:
            print(f"推送失败：{result}", file=sys.stderr)
            return 1
        print("已推送到企业微信", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())