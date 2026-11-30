"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import json
import os
import pathlib

from .summarize import filter_since

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"


def fetch_messages(chat_id, since=None):
    """返回消息列表，``since`` 之后（含）的消息才会被保留。

    线上走 lark-cli；本地/测试环境读 sample_data。
    ``since`` 的写法见 :func:`weekly_report.summarize.parse_since`。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
    else:
        raise NotImplementedError("在线拉取尚未接入，见 Issue #4")
    return filter_since(messages, since)