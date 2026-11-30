#!/usr/bin/env python3
"""Build the gateway binary and/or the two course images from this repository."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parent.parent


def run(argv, cwd=ROOT):
    print("Running:", " ".join(map(str, argv)), flush=True)
    subprocess.run(list(map(str, argv)), cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gateway", action="store_true")
    parser.add_argument("--images", action="store_true")
    parser.add_argument("--rebuild", action="store_true", help="rebuild images even if tags exist")
    args = parser.parse_args()
    if not (args.gateway or args.images):
        parser.error("choose --gateway and/or --images")
    if args.gateway:
        go = shutil.which("go")
        if not go:
            local = Path.home()/".local/bin/go"
            go = str(local) if local.exists() else None
        if not go:
            raise SystemExit("需要安装 Go 1.26.2 或以上版本，并加入 PATH")
        source = json.loads((ROOT/"docs/source-versions.json").read_text())["llm-gateway"]["commit"]
        run([go, "build", "-ldflags", "-s -w -X main.version=source-" + source[:12],
             "-o", "bin/llm-gateway", "./cmd/llm-gateway"], ROOT/"llm-gateway")
    if args.images:
        run(["docker", "info", "--format", "{{.ServerVersion}}"])
        lock = {}
        for line in (ROOT/"ai-coding-course/platform/sandbox/versions.lock").read_text().splitlines():
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                lock[k] = v
        base = lock["HERMES_BASE"]
        def exists(tag):
            return subprocess.run(["docker", "image", "inspect", tag], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL).returncode == 0
        if args.rebuild or not exists(base):
            # The checked-in build recipe adds APT caching/retries to the pinned Hermes source recipe.
            run(["docker", "build", "--platform", "linux/arm64", "-f", ROOT/"dev-tools/Dockerfile.hermes-base",
                 "-t", base, ROOT/"hermes-agent"])
        stamp = subprocess.check_output(["bash", "stamp.sh"], cwd=ROOT/"ai-coding-course/platform/sandbox", text=True).strip()
        tag = "microclass/sandbox:" + stamp
        if args.rebuild or not exists(tag):
            run(["bash", "build.sh"], ROOT/"ai-coding-course/platform/sandbox")
        else:
            run(["docker", "tag", tag, "microclass/sandbox:current"])
        ids = {t: subprocess.check_output(["docker", "image", "inspect", "--format", "{{.Id}}", t], text=True).strip()
               for t in [base, tag]}
        out = ROOT/".microclass-runtime/build/current-images.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"recorded_at": time.time(), "images": ids, "stamp": stamp,
                       "base_recipe_sha256": hashlib.sha256((ROOT/"dev-tools/Dockerfile.hermes-base").read_bytes()).hexdigest()}, indent=2)+"\n")
        print("Image IDs recorded in", out)


if __name__ == "__main__":
    main()
