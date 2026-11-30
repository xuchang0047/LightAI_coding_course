import json
from collections import Counter

from oncall_digest.format import (build_wechat_payload, render_digest,
                                  render_wechat_card)


def test_render_digest_mentions_team_and_ack_when_given():
    out = render_digest(
        "2026-08-17",
        3,
        Counter({"zhangwei": 3}),
        {"zhangwei": 51.0},
        "02",
        Counter({"P1": 2}),
        team="交易组",
        ack={"zhangwei": 9.0},
    )
    assert "# 值班日报 · 2026-08-17 · 交易组" in out
    assert "- zhangwei × 3，平均响应 9 分钟，平均关闭 51 分钟" in out


def test_wechat_card_payload_is_valid_json_with_per_person_latency():
    out = render_wechat_card(
        "2026-08-17",
        2,
        Counter({"zhangwei": 2}),
        {"zhangwei": 42.0},
        "02",
        Counter({"P2": 2}),
        team="交易组",
        ack={"zhangwei": 7.0},
    )
    payload = json.loads(out)
    assert payload["msgtype"] == "template_card"
    card = payload["template_card"]
    assert card["main_title"]["title"] == "值班日报 · 2026-08-17 · 交易组"
    rows = {row["keyname"]: row["value"] for row in card["horizontal_content_list"]}
    assert rows["zhangwei"] == "2 次 · 平均响应 7 分钟 · 平均关闭 42 分钟"
    assert rows["严重级别"] == "P2：2"


def test_wechat_markdown_payload_has_content():
    payload = build_wechat_payload(
        "2026-08-20", 0, Counter(), {}, None, Counter(), msgtype="markdown"
    )
    assert payload["msgtype"] == "markdown"
    assert "（今日无告警）" in payload["markdown"]["content"]


def test_wechat_payload_rejects_unknown_msgtype():
    try:
        build_wechat_payload("2026-08-20", 0, Counter(), {}, None, Counter(),
                             msgtype="text")
    except ValueError:
        pass
    else:  # pragma: no cover
        raise AssertionError("未知 msgtype 应该报错")