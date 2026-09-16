from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.maintenance.health import validate_health_snapshot


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate Project 09 maintenance health snapshot"
    )
    parser.add_argument("snapshot", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = args.snapshot if args.snapshot.is_absolute() else ROOT / args.snapshot
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    result = validate_health_snapshot(payload, require_ci_provenance=True)
    print(json.dumps({"snapshot": str(path), **result}, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
