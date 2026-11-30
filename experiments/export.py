"""Publish a portable result snapshot without local workspace directories or credentials."""
import os
from pathlib import Path
import shutil

from .common import read, write


def export(output, destination, include_unreviewed=False):
    output, destination = Path(output).resolve(), Path(destination).resolve()
    if destination.exists():
        raise ValueError("导出目标已存在；请使用新名称保留历史结果")
    if destination == output or output in destination.parents:
        raise ValueError("导出目录必须在实验运行目录之外")
    manifests=list((output/"variants").glob("*/*/manifest.json"))
    if not manifests:
        raise ValueError("还没有可导出的实验记录")
    pending=[p for p in manifests if not (p.parent/"review.json").exists()]
    if pending and not include_unreviewed:
        raise ValueError(f"仍有 {len(pending)} 条可见记录未人工复核；需要供人复核的快照时明确使用 --include-unreviewed")
    secrets=[v.encode() for k,v in os.environ.items() if any(s in k.upper() for s in ("API_KEY","ACCESS_KEY","SECRET","TOKEN")) and len(v)>=12]
    token_file=os.environ.get("JUDGE_TOKEN_FILE")
    if token_file and Path(token_file).expanduser().is_file():
        secrets.append(Path(token_file).expanduser().read_bytes().strip())
    files=[]
    complete_cases={p.parent.name for p in (output/"bases").glob("*/base.json")}
    for p in output.rglob("*"):
        rel=p.relative_to(output)
        if len(rel.parts)>1 and rel.parts[0]=="bases" and rel.parts[1] not in complete_cases:continue
        if p.name.endswith(".tmp"):continue
        if any(part in {"workspace","__pycache__",".pytest_cache",".git"} for part in rel.parts):continue
        if p.is_symlink():
            raise ValueError("导出中发现符号链接，请单独检查："+str(rel))
        if not p.is_file():continue
        data=p.read_bytes()
        if any(secret in data for secret in secrets):
            raise ValueError("文件包含本机配置的真实凭证，已停止导出："+str(rel))
        files.append((p,rel))
    for p,rel in files:
        target=destination/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    write(destination/"EXPORT.json",{"status":"includes_unreviewed_material" if pending else "all_variants_human_reviewed",
          "files":len(files),"base_records":len(complete_cases),"visible_variants":len(manifests),"unreviewed_variants":len(pending),
          "note":"本快照不包含模型 API Key；人工标签和程序建议分开保存。"})
    return destination
