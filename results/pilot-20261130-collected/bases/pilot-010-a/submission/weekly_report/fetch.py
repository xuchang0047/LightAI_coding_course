"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import json
import os
import pathlib

from .summarize import filter_since

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"


def fetch_messages(chat_id, since=None):
    """返回消息列表。

    线上走 lark-cli；本地/测试环境读 sample_data。
    since 为 None 时返回全部消息，否则只返回 ts >= since 的消息
    （since 可传 datetime / date / ISO 字符串）。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
        return filter_since(messages, since)
    raise NotImplementedError("在线拉取尚未接入，见 Issue #4")