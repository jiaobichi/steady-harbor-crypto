#!/usr/bin/env python3
"""Grader entrypoint (Python 3.13, stdlib only, no network, no secrets).

Copies PREDICTED.json from the repository root to /output/PREDICTED.json
(or $MAKEFUN_OUTPUT_DIR/PREDICTED.json when that env var is set).
Falls back to ./output/ for local dry runs. Deterministic bytes.
"""
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    src = ROOT / "PREDICTED.json"
    if not src.is_file():
        print("PREDICTED.json missing at repository root", file=sys.stderr)
        return 1
    candidates = []
    env_out = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_out:
        candidates.append(Path(env_out))
    candidates += [Path("/output"), ROOT / "output"]
    for dest_dir in candidates:
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest_dir / "PREDICTED.json")
            print(f"copied PREDICTED.json -> {dest_dir / 'PREDICTED.json'}")
            return 0
        except OSError:
            continue
    print("no writable output directory", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
