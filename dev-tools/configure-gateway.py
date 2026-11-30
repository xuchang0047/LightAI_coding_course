#!/usr/bin/env python3
"""Apply local provider configuration through the gateway's existing MCP API."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import urllib.request


ROOT = Path(__file__).resolve().parent.parent


def settings():
    provider = {
        "name": os.environ["LLM_GATEWAY_PROVIDER_NAME"],
        "kind": os.environ["LLM_GATEWAY_PROVIDER_KIND"],
        "openai_base_url": os.environ["LLM_GATEWAY_PROVIDER_OPENAI_BASE_URL"],
        "anthropic_base_url": os.environ["LLM_GATEWAY_PROVIDER_ANTHROPIC_BASE_URL"],
        "is_default": True,
    }
    model = os.environ["MICROCLASS_UPSTREAM_MODEL"]
    aliases = {model}
    lock = ROOT / "ai-coding-course/platform/sandbox/versions.lock"
    for line in lock.read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep and key in {"MODEL", "CODEX_MODEL"} and value.strip():
            aliases.add(value.strip())
    spec = importlib.util.spec_from_file_location(
        "microclass_local_judge", ROOT / "ai-coding-course/curriculum/rubric/judge.py")
    judge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge)
    aliases.add(judge.MODEL)
    return provider, model, sorted(aliases)


def configure(wait_seconds=30, check_only=False):
    provider, model, aliases = settings()
    api_key = os.environ.get("LLM_GATEWAY_PROVIDER_API_KEY", "")
    if check_only:
        print(json.dumps({"provider": provider, "upstream_model": model,
                          "aliases": aliases, "api_key_configured": bool(api_key)},
                         ensure_ascii=False, indent=2))
        return 0
    if not api_key:
        print("尚未填写模型 API Key；请编辑 ~/.config/llm-gateway/provider.env。")
        return 0

    base = os.environ.get("MICROCLASS_GATEWAY_ADMIN", "http://127.0.0.1:7421").rstrip("/")
    token_path = Path(os.environ.get(
        "MICROCLASS_GATEWAY_TOKEN_FILE", "~/.config/llm-gateway/token")).expanduser()
    deadline = time.monotonic() + wait_seconds
    while True:
        try:
            with urllib.request.urlopen(base + "/healthz", timeout=2) as response:
                if json.load(response).get("status") == "ok":
                    break
        except OSError:
            pass
        if time.monotonic() >= deadline:
            raise RuntimeError("网关未就绪，无法应用模型配置")
        time.sleep(0.5)

    token = token_path.read_text().strip()

    def call(name, arguments):
        payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": name, "arguments": arguments}}
        request = urllib.request.Request(
            base + "/mcp", data=json.dumps(payload).encode(),
            headers={"Authorization": "Bearer " + token,
                     "Content-Type": "application/json",
                     "Accept": "application/json, text/event-stream"})
        with urllib.request.urlopen(request, timeout=10) as response:
            reply = json.load(response)
        result = reply.get("result", {})
        if "error" in reply or result.get("isError"):
            # Do not echo arbitrary remote errors: they may include credentials.
            raise RuntimeError("网关管理操作失败：" + name)
        return json.loads(result["content"][0]["text"])

    existing = next((p for p in call("list_providers", {})
                     if p["name"] == provider["name"]), None)
    if existing is None:
        call("add_provider", {**provider, "api_key": api_key})
    else:
        for key in ("kind", "openai_base_url", "anthropic_base_url"):
            if existing.get(key) != provider[key]:
                raise RuntimeError("已存在同名但配置不同的 provider，请先检查网关配置")
    call("set_default_provider", {"name": provider["name"]})
    for alias in aliases:
        call("set_model_alias", {"alias": alias, "provider_name": provider["name"],
                                 "upstream_model": model, "mode": "static"})
    print("已配置 provider " + provider["name"] + "，实际模型 " + model)
    print("课程别名均路由到上述实际模型：" + "、".join(aliases))
    print("这只完成路由配置；真实模型与工具调用仍需运行期体检确认。")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只检查配置，不连接网关或模型")
    args = parser.parse_args()
    try:
        sys.exit(configure(check_only=args.check))
    except Exception as exc:
        print("配置未完成：" + (str(exc) if isinstance(exc, (RuntimeError, KeyError))
                               else type(exc).__name__), file=sys.stderr)
        sys.exit(1)
