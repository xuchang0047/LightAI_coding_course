from collections import Counter

from oncall_digest.format import render_wecom_card


def test_wecom_card_is_robot_payload():
    card = render_wecom_card(
        "2026-08-17",
        7,
        Counter({"zhangwei": 3, "liyang": 2}),
        {"zhangwei": 8.0, "liyang": 14.5},
        {"zhangwei": 45.0},
        "02",
        Counter({"P1": 2}),
    )
    assert card["msgtype"] == "markdown"
    content = card["markdown"]["content"]
    assert "值班日报 · 2026-08-17" in content
    # 总数用 <font color="warning"> 高亮，牌子上更醒目
    assert '告警总数：<font color="warning">7</font>' in content
    assert "最忙时段：02 点" in content
    assert "P1 × 2" in content
    # 每个人的响应（认领）耗时都要进卡片
    assert "zhangwei：3 次 · 平均响应 8 分钟 · 平均处理 45 分钟" in content
    # 没有闭环记录的 liyang 只显示响应耗时，不编造处理耗时
    assert "liyang：2 次 · 平均响应 14 分钟" in content
    assert "liyang：2 次 · 平均响应 14 分钟 ·" not in content


def test_wecom_card_handles_quiet_day():
    card = render_wecom_card("2026-08-20", 0, Counter(), {}, {}, None, Counter())
    content = card["markdown"]["content"]
    assert "今日无告警" in content
    assert "最忙时段：02 点" not in content