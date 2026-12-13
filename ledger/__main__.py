"""支持 `python -m ledger` 运行。"""

from ledger.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
