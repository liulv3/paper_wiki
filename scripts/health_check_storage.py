from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_config
from src.storage_health import StorageHealthError, run_storage_health_check


def main() -> int:
    try:
        config = load_config(PROJECT_ROOT)
        for message in run_storage_health_check(config):
            print(message)
    except StorageHealthError as exc:
        print(f"Storage health check failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Storage health check failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
