"""README 里的 `python oncall.py ...` 入口，等价于 python -m oncall_digest.cli。"""
import sys

from oncall_digest.cli import main

if __name__ == "__main__":
    sys.exit(main())