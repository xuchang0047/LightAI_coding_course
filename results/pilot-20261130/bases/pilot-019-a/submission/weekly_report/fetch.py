"""从飞书群拉取消息。测试环境下走本地样例数据，不打网络。"""
import datetime as dt
import json
import os
import pathlib
import re

SAMPLE = pathlib.Path(__file__).parent.parent / "sample_data" / "messages.json"

_RELATIVE = re.compile(r"^(\d+)([dhm])$")
_UNIT = {"d": "days", "h": "hours", "m": "minutes"}


def parse_since(since, now=None):
    """把 `--since` 的值解析成 datetime。

    支持三种写法：
      - ISO 日期/时间：``2026-08-13``、``2026-08-13T09:00:00``
      - 相对时间：``7d`` / ``24h`` / ``30m``（相对当前时间往前推）
    """
    if isinstance(since, dt.datetime):
        return since
    if not isinstance(since, str) or not since.strip():
        raise ValueError(f"无法解析 --since 的值：{since!r}")
    text = since.strip()
    m = _RELATIVE.match(text)
    if m:
        n = int(m.group(1))
        return (now or dt.datetime.now()) - dt.timedelta(**{_UNIT[m.group(2)]: n})
    try:
        return dt.datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(
            f"无法解析 --since 的值：{since!r}（可用 2026-08-13 或 7d）"
        ) from exc


def _message_ts(message):
    return dt.datetime.fromisoformat(message["ts"])


def filter_since(messages, since, now=None):
    """只保留时间戳不早于 `since` 的消息。"""
    cutoff = parse_since(since, now=now)
    kept = []
    for message in messages:
        ts = _message_ts(message)
        # 一边带时区一边不带时区时，统一按不带时区的本地时间比较。
        if (ts.tzinfo is None) != (cutoff.tzinfo is None):
            ts = ts.replace(tzinfo=None)
            cutoff = cutoff.replace(tzinfo=None)
        if ts >= cutoff:
            kept.append(message)
    return kept


def fetch_messages(chat_id, since=None):
    """返回消息列表。

    线上走 lark-cli；本地/测试环境读 sample_data。
    传入 ``since`` 时只返回该时间点之后的消息。
    """
    if os.environ.get("WEEKLY_REPORT_OFFLINE", "1") == "1":
        messages = json.loads(SAMPLE.read_text(encoding="utf-8"))
    else:
        raise NotImplementedError("在线拉取尚未接入，见 Issue #4")
    if since is not None:
        messages = filter_since(messages, since)
    return messages