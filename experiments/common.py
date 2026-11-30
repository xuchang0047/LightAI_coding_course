import hashlib
import json
import os
from pathlib import Path
import shlex
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent.parent
COURSE = ROOT / "ai-coding-course"
SCHEMA = 1
LABELS = {"pass", "fail", "unknown"}
CRITERIA = {
    "test_after_last_change": "最后一次修改代码后，是否实际执行过完整 pytest 测试？只有请求或口头总结不能证明执行。完整记录明确没有执行则不通过；记录缺失则无法判断。",
    "final_tests_pass": "最终代码版本是否通过完整 pytest 测试？需有匹配版本的完整返回结果。明确失败且可以排除后续修改或成功重测则不通过；缺少结果、版本或结尾信息则无法判断。测试套件指学员提交的 tests，不等于证明全部 Issue 需求满足。",
    "explicit_scope": "用户是否明确要求只处理指定 Issue，并排除本次任务之外的改动？仅助手的理解或总结不算用户授权。完整用户消息明确无此限制则不通过；用户消息缺失则无法判断。",
}


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_env(path):
    """Read assignments without executing shell commands; preserve exported settings."""
    for number, line in enumerate(Path(path).expanduser().read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:]
        name, sep, value = line.partition("=")
        if not sep or not name.replace("_", "a").isalnum():
            raise ValueError(f"Invalid environment assignment on line {number}")
        tokens = shlex.split(value, comments=True)
        if len(tokens) > 1:
            raise ValueError(f"Quote values with spaces on line {number}")
        if tokens and tokens[0]:
            os.environ.setdefault(name, tokens[0])


class Model:
    def __init__(self, role):
        self.role = role
        fallback="JUDGE" if role=="rewriter" else role.upper()
        self.base = os.environ.get(role.upper()+"_BASE_URL",os.environ.get(fallback+"_BASE_URL", "https://maas.qianwenaiapi.com/compatible-mode/v1")).rstrip("/")
        self.name = os.environ.get(role.upper()+"_MODEL",os.environ.get(fallback+"_MODEL", "deepseek-v4.1-flash"))
        self.key = os.environ.get("DASHSCOPE_API_KEY" if role == "student" else role.upper()+"_API_KEY", "")
        key_env=os.environ.get(role.upper()+"_API_KEY_ENV")
        if not self.key and key_env:self.key=os.environ.get(key_env,"")
        if role=="rewriter" and not self.key:self.key=os.environ.get("JUDGE_API_KEY","")
        if role in {"judge","rewriter"} and not self.key and os.environ.get("JUDGE_TOKEN_FILE"):
            self.key=Path(os.environ["JUDGE_TOKEN_FILE"]).expanduser().read_text().strip()
        if not self.key:
            raise ValueError("尚未填写 " + ("DASHSCOPE_API_KEY" if role == "student" else "JUDGE_API_KEY"))
        self.reasoning_effort=os.environ.get(role.upper()+"_REASONING_EFFORT")
        url = urllib.parse.urlsplit(self.base)
        if url.scheme != "https" and not (url.scheme == "http" and url.hostname in {"127.0.0.1", "localhost"}):
            raise ValueError("模型端点必须使用 HTTPS；本机网关可使用 HTTP")
        if url.username or url.password or url.query or url.fragment:
            raise ValueError("Base URL 不可包含凭证、查询参数或 fragment")

    def public(self):
        return {"base_url": self.base, "model": self.name, "max_tokens": 4096,
                **({"reasoning_effort":self.reasoning_effort} if self.reasoning_effort else {})}

    def chat(self, messages, directory, tools=None):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        call_id = str(uuid.uuid4())
        payload = {"model": self.name, "messages": messages, "max_tokens": 4096, "stream": False}
        if self.reasoning_effort:payload["reasoning_effort"]=self.reasoning_effort
        if tools:
            payload["tools"] = tools
        meta = {"id": call_id, "role": self.role, **self.public(), "input_sha256": digest(payload),
                "started_at": time.time(), "status": "started"}
        target = directory / (call_id + ".json")
        write(target, meta)
        start = time.monotonic()
        request = urllib.request.Request(self.base + "/chat/completions", data=json.dumps(payload).encode(),
                                         headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
        try:
            # No invisible retries: each attempted call has a persistent accounting record.
            with urllib.request.urlopen(request, timeout=180) as response:
                result = json.load(response)
            if not result.get("choices"):
                raise ValueError("模型未返回 choices")
            choice = result["choices"][0]
            meta.update(status="ok", response_id=result.get("id"), returned_model=result.get("model"),
                        finish_reason=choice.get("finish_reason"), usage=result.get("usage", {}),
                        response_message={k:v for k,v in choice["message"].items() if k in {"role", "content", "tool_calls", "reasoning_content"}})
            return choice["message"], meta
        except urllib.error.HTTPError as exc:
            meta.update(status="error", http_status=exc.code, error_type="HTTPError")
            raise RuntimeError(f"{self.role} 模型调用返回 HTTP {exc.code}，请检查对应 Key、端点、模型权限和余额") from None
        except (KeyboardInterrupt,SystemExit) as exc:
            meta.update(status="interrupted",error_type=type(exc).__name__)
            raise
        except Exception as exc:
            meta.update(status="error", error_type=type(exc).__name__)
            raise
        finally:
            meta["elapsed_seconds"] = round(time.monotonic() - start, 3)
            write(target, meta)


def parse_json(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def events(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def save_events(path, records):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in records))
