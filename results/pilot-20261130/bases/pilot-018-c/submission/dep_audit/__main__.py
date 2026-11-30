"""允许 python -m dep_audit 直接跑。"""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())