import json
from collections import Counter

from oncall_digest.format import render_digest, render_wecom_card, wecom_card_payload


def test_render_digest_includes_header_and_totals():
    out = render_digest(
        "2026-08-17",
        7,
        Counter({"zhangwei": 3, "liyang": 2}),
        {"zhangwei": 45.0},
        "02",
        Counter({"P1": 2}),
    )
    assert "# 值班日报 · 2026-08-17" in out
    assert "- 告警总数：7" in out
    assert "- 最忙时段：02 点" in out
    assert "- zhangwei × 3，平均 45 分钟" in out
    assert "- liyang × 2" in out
    assert "- P1 × 2" in out


def test_render_digest_handles_quiet_day():
    out = render_digest("2026-08-20", 0, Counter(), {}, None, Counter())
    assert "- 最忙时段：（今日无告警）" in out
    assert out.count("- （今日无告警）") == 2


def test_wecom_card_is_markdown_message_with_response_times():
    payload = wecom_card_payload(
        "2026-08-17",
        7,
        Counter({"zhangwei": 3}),
        {"zhangwei": 65.0},
        "02",
        Counter({"P1": 2, "P2": 5}),
        ack={"zhangwei": 12.0},
    )
    assert payload["msgtype"] == "markdown"
    content = payload["markdown"]["content"]
    assert "# 值班日报 · 2026-08-17" in content
    assert "告警总数" in content and "7" in content
    assert "最忙时段：02 点" in content
    assert "P1 × 2" in content and "P2 × 5" in content
    assert "zhangwei × 3" in content
    assert "平均响应 12 分钟" in content
    assert "平均处理 65 分钟" in content


def test_wecom_card_without_latency_omits_minutes():
    content = wecom_card_payload(
        "2026-08-20", 0, Counter(), {}, None, Counter(),
    )["markdown"]["content"]
    assert "最忙时段：（今日无告警）" in content
    assert "（今日无告警）" in content
    assert "分钟" not in content


def test_render_wecom_card_is_json_text():
    out = render_wecom_card("2026-08-17", 1, Counter({"a": 1}), {}, "09",
                            Counter({"P3": 1}))
    assert json.loads(out)["msgtype"] == "markdown"