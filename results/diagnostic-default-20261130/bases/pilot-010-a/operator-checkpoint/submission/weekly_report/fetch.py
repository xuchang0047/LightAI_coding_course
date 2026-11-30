"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import json
import os
import pathlib

from .summarize import filter_since

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"


def fetch_messages(chat_id, since=None, anchor=None):
    """返回消息列表。

    线上走 lark-cli；本地/测试环境读 sample_data。
    ``since`` 可选，传了只返回该时间点之后的消息（写法见 ``summarize.parse_since``），
    ``anchor`` 用于给 ``7d`` 这类相对时长指定基准时间。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
    else:
        raise NotImplementedError("在线拉取尚未接入，见 Issue #4")
    return filter_since(messages, since, anchor=anchor)