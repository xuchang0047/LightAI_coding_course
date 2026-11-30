"""命令行入口：python -m dep_audit.cli --project <名字>

退出码：
  0  正常（或未开启 --fail-on）
  1  有依赖的风险等级达到/超过 --fail-on 指定的等级
  2  参数错误（argparse 默认行为）
"""
import argparse
import pathlib
import sys

from .classify import UNKNOWN, classify_all
from .report import render_json, render_markdown
from .scan import scan_dependencies

# --fail-on 的比较基准，数字越大越严重。
# 未知许可证没法排除风险，按最高等级处理：--fail-on high 时未知许可证同样会卡住合并。
FAIL_RANK = {"low": 0, "medium": 1, "high": 2, UNKNOWN: 3}


def build_parser():
    parser = argparse.ArgumentParser(description="扫描依赖清单，输出许可证风险报告")
    parser.add_argument("--project", default="风控后台", help="项目名，用于报告标题")
    parser.add_argument("--manifest", default=None, help="依赖清单路径，默认读 sample_data/")
    parser.add_argument(
        "--include-transitive",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="是否连间接依赖一起审（默认：是）",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="报告格式，默认 markdown",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="报告写到文件，默认打印到 stdout；- 表示 stdout",
    )
    parser.add_argument(
        "--fail-on",
        choices=("low", "medium", "high", UNKNOWN),
        default=None,
        help="有依赖风险达到或超过该等级时以退出码 1 结束（用于 CI 卡合并）",
    )
    return parser


def exit_code_for(classified, fail_on):
    """按 --fail-on 计算退出码。未知许可证按最高等级处理。"""
    if not fail_on:
        return 0
    threshold = FAIL_RANK[fail_on]
    return 1 if any(FAIL_RANK.get(dep["risk"], len(FAIL_RANK)) >= threshold for dep in classified) else 0


def main(argv=None):
    args = build_parser().parse_args(argv)

    classified = classify_all(scan_dependencies(args.manifest, args.include_transitive))
    if args.format == "json":
        report = render_json(args.project, classified)
    else:
        report = render_markdown(args.project, classified)

    if args.output and args.output != "-":
        path = pathlib.Path(args.output)
        if path.parent and not path.parent.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)

    return exit_code_for(classified, args.fail_on)


if __name__ == "__main__":
    raise SystemExit(main())