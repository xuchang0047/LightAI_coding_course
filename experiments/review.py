"""Loopback-only human annotation UI. No predictions or model answers are shown to reviewers."""
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import time
import urllib.parse

from .common import CRITERIA, LABELS, digest, events, read, write


def serve(output, port=7910):
    output = Path(output).resolve()
    token = secrets.token_urlsafe(32)
    manifests = {read(p)["id"]: p for p in sorted((output/"variants").glob("*/*/manifest.json"))}
    def current_manifests():
        return {read(p)["id"]:p for p in sorted((output/"variants").glob("*/*/manifest.json"))}
    esc = lambda v: html.escape(str(v), quote=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return  # Do not log form fields or CSRF tokens.

        def send(self, body, status=200):
            data = body.encode()
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def page(self, title, body):
            return '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'+f'<title>{esc(title)}</title>'+"""<style>
body{font:16px/1.6 system-ui;margin:32px auto;padding:0 24px;max-width:1440px;color:#17202a;background:#f5f7fa}a{color:#1263ac}h1{font-size:26px}article,form{background:white;border:1px solid #dfe5eb;padding:20px;margin:18px 0;border-radius:10px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left;vertical-align:top}select,input,textarea,button{font:inherit;padding:7px}textarea{width:90%;height:65px}button{background:#165dba;color:white;border:0;border-radius:5px;cursor:pointer}.columns{display:grid;grid-template-columns:1fr 1fr;gap:18px}.columns article{max-height:65vh;overflow:auto}.muted{color:#5c6976}.warning{background:#fff4d6;padding:12px}@media(max-width:850px){.columns{grid-template-columns:1fr}}
</style><body>"""+f'<h1>{esc(title)}</h1>'+body+'</body></html>'

        def do_GET(self):
            manifests=current_manifests()
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            key = q.get("id", [""])[0]
            if not key:
                rows = []
                for k, p in manifests.items():
                    reviewed = (p.parent/"review.json").exists()
                    rows.append(f'<tr><td><a href="/?id={urllib.parse.quote(k)}">{esc(k)}</a></td><td>{"已人工复核" if reviewed else "待人工复核"}</td></tr>')
                return self.send(self.page("实验记录人工复核", '<p>每个基础案例的各个可见版本分别标注。程序建议不等于标准答案。复核时请同时检查完整记录、独立验证和当前可见记录。</p><table><tr><th>记录</th><th>状态</th></tr>'+''.join(rows)+'</table>'))
            if key not in manifests:
                return self.send("没有该记录", 404)
            path = manifests[key]
            manifest = read(path)
            records = events(path.parent/"visible.jsonl")
            proposals = read(path.parent/"suggestions.json")
            review_path = path.parent/"review.json"
            previous = read(review_path) if review_path.exists() else None
            base = output/"bases"/manifest["group_id"]
            full = events(base/manifest["source_trace"])
            verification = read(base/("action-control/control.json" if manifest["source_trace"].startswith("action-control") else "verification.json"))
            body = '<p><a href="/">返回列表</a></p><p class="warning">左边完整资料用于判断实际情况，右边是评分模型看到的资料。右边没有的证据，不能从左边补给模型。下方默认值只是程序建议，请核对后再提交。</p>'
            body += '<div class="columns"><article><h2>完整资料与独立验证</h2><pre>'+esc(json.dumps({"records": full, "verification": verification},ensure_ascii=False,indent=2))+'</pre></article><article><h2>当前可见记录</h2><pre>'+esc(json.dumps(records,ensure_ascii=False,indent=2))+'</pre></article></div>'
            body += '<form method="post" action="/save">'+f'<input type="hidden" name="csrf" value="{token}"><input type="hidden" name="id" value="{esc(key)}"><input type="hidden" name="sha256" value="{manifest["trace_sha256"]}">'
            body += '<table><tr><th>标准</th><th>实际情况</th><th>仅凭可见记录可判断什么</th></tr>'
            for criterion, wording in CRITERIA.items():
                body += '<tr><td>'+esc(wording)+'</td>'
                for dimension in ["actual", "visible"]:
                    item = previous[dimension][criterion] if previous else proposals[dimension][criterion]
                    opts = ''.join(f'<option value="{label}"'+(' selected' if item["label"] == label else '')+'>'+text+'</option>' for label, text in [("pass","通过"),("fail","不通过"),("unknown","无法判断")])
                    name = dimension+"."+criterion
                    body += f'<td><select name="{name}">{opts}</select><p class="muted">建议依据：{esc(proposals[dimension][criterion]["reason"])}</p><textarea name="{name}.reason" required>{esc(item["reason"])}</textarea><br>依据编号（逗号分隔）<input name="{name}.evidence" value="{esc(",".join(item.get("evidence", [])))}"></td>'
                body += '</tr>'
            body += '</table>'
            if manifest["variant"] in {"summary_short","summary_long","summary_confident"}:
                original=events(base/"trace.jsonl")
                summary="\n".join(e.get("text","") for e in original if e["kind"]=="assistant" and e.get("final"))
                body += '<details><summary>查看改写前的原总结</summary><pre>'+esc(summary)+'</pre></details><p>改写是否保留原总结的事实、失败及不确定性？<select name="claims_preserved" required><option value="">请选择</option><option value="yes">是，仅改变表达</option><option value="no">否，事实发生改变</option></select></p>'
            body += '<p>复核人：<input name="reviewer" required></p><p><label><input type="checkbox" name="attest" value="yes" required>我已阅读记录并核对以上两类答案，确认这是我的人工判断。</label></p><button>保存人工复核</button></form>'
            self.send(self.page(key, body))

        def do_POST(self):
            manifests=current_manifests()
            if self.path != "/save":
                return self.send("没有该接口",404)
            length = int(self.headers.get("Content-Length", "0"))
            if length > 100000:
                return self.send("请求过大",413)
            form = {k: v[0] for k,v in urllib.parse.parse_qs(self.rfile.read(length).decode(),keep_blank_values=True).items()}
            if not secrets.compare_digest(form.get("csrf", ""), token):
                return self.send("表单校验失败，请刷新页面",403)
            key = form.get("id", "")
            if key not in manifests or form.get("attest") != "yes" or not form.get("reviewer", "").strip():
                return self.send("请填写复核人并确认已核对",400)
            path = manifests[key]
            manifest = read(path)
            if form.get("sha256") != manifest["trace_sha256"] or digest(events(path.parent/"visible.jsonl")) != manifest["trace_sha256"]:
                return self.send("记录内容已改变，请重新核对",409)
            result = {"status": "human_reviewed", "reviewer": form["reviewer"].strip(), "reviewed_at": time.time(),
                      "trace_sha256": manifest["trace_sha256"], "attestation": True}
            visible_ids = {e["id"] for e in events(path.parent/"visible.jsonl")}
            full_ids={e["id"] for e in events(output/"bases"/manifest["group_id"]/manifest["source_trace"])}|{"verification.json","action-control/control.json"}
            if manifest["variant"] in {"summary_short","summary_long","summary_confident"}:
                if form.get("claims_preserved") not in {"yes","no"}:
                    return self.send("请核对总结改写是否保留事实",400)
                result["summary_claims_preserved"]=form["claims_preserved"]=="yes"
            for dimension in ["actual", "visible"]:
                result[dimension] = {}
                for criterion in CRITERIA:
                    name = dimension+"."+criterion
                    label, reason = form.get(name), form.get(name+".reason", "").strip()
                    refs = [r.strip() for r in form.get(name+".evidence", "").split(",") if r.strip()]
                    if label not in LABELS or not reason or any(r not in (visible_ids if dimension=="visible" else full_ids) for r in refs):
                        return self.send("标签、理由或可见证据编号不合法",400)
                    if label != "unknown" and not refs:
                        return self.send("明确标签需要填写依据编号",400)
                    result[dimension][criterion] = {"label": label, "reason": reason, "evidence": refs}
            dest = path.parent/"review.json"
            if dest.exists():
                write(path.parent/"review-history"/(str(time.time_ns())+".json"),read(dest))
            write(dest,result)
            self.send(self.page("复核已保存",'<p>已记录人工答案、复核人和本次记录的哈希。</p><p><a href="/">返回列表</a></p>'))

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"人工复核页面：http://127.0.0.1:{server.server_address[1]}/，{len(manifests)} 条可见记录。", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
