"""把原始消息汇总成周报需要的统计量。"""
from collections import Counter
from datetime import datetime, timedelta


def count_by_author(messages):
    """每个人发了多少条消息。"""
    return Counter(m["sender"] for m in messages)


def count_words(messages):
    """每个人一共写了多少字（粗略按空白切分）。"""
    out = Counter()
    for m in messages:
        out[m["sender"]] += len(m["text"].split())
    return out


def top_contributors(counts, n=3):
    """按数量取前 n 名（发言最多的排在最前面）。

    并列时保持首次出现的顺序，结果稳定。
    """
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    return [name for name, _ in ranked[:n]]


def collect_topics(messages):
    """抽出被 # 标记的话题。"""
    topics = Counter()
    for m in messages:
        for token in m["text"].split():
            if token.startswith("#") and len(token) > 1:
                topics[token[1:]] += 1
    return topics


def parse_since(value):
    """把 --since 的取值解析成 datetime。

    支持绝对时间（``2026-08-11`` / ``2026-08-11T09:00:00``）和
    相对时间（``7d`` 表示 7 天前，``2w`` 表示 2 周前，``36h`` 表示 36 小时前）。
    无法解析时抛 ValueError。
    """
    if isinstance(value, datetime):
        return value

    text = str(value).strip()
    if not text:
        raise ValueError("--since 不能为空")

    unit = text[-1].lower()
    if unit in ("d", "w", "h") and text[:-1].isdigit():
        amount = int(text[:-1])
        delta = {
            "h": timedelta(hours=amount),
            "d": timedelta(days=amount),
            "w": timedelta(weeks=amount),
        }[unit]
        return datetime.now() - delta

    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue

    raise ValueError(f"无法识别的 --since 取值：{value!r}（示例：2026-08-11 / 2026-08-11T09:00:00 / 7d）")


def message_time(message):
    """取一条消息的时间戳。缺字段或格式不对时抛 ValueError。"""
    raw = message.get("ts")
    if not raw:
        raise ValueError(f"消息缺少 ts 字段：{message!r}")
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    raise ValueError(f"无法解析消息时间戳：{raw!r}")


def filter_since(messages, since):
    """只保留 since 之后（含）的消息；since 为 None 时原样返回。"""
    if since is None:
        return list(messages)
    start = parse_since(since)
    return [m for m in messages if message_time(m) >= start]