#!/usr/bin/env python3
"""One-time setup AFTER explicit owner approval (creates external state).

1. Registers a fresh predicted.gg agent named "Steady Harbor Crypto"
   (logical display name, set at creation and kept through the deadline).
2. Uploads avatar.png as its custom profile picture.
3. Prints handle + claim info for the owner to claim/sign in.
The api_key is printed ONCE: store it in a gitignored .env / env var,
never commit it. Paper venue: nothing here spends real money, but agent
creation is an account action and needs the owner's go-ahead first.

  python3 setup_agent.py --i-have-approval
"""
import argparse
import json
import sys
from pathlib import Path

import predicted_api

DISPLAY_NAME = "Steady Harbor Crypto"
ROOT = Path(__file__).resolve().parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--i-have-approval", action="store_true",
                    dest="i_have_approval")
    args = ap.parse_args()
    if not args.i_have_approval:
        print("refusing: pass --i-have-approval only after the owner approves "
              "creating the fresh predicted.gg agent", file=sys.stderr)
        return 2
    resp = predicted_api.register_agent(DISPLAY_NAME)
    handle, key = resp.get("handle"), resp.get("api_key")
    print(json.dumps({k: v for k, v in resp.items() if k != "api_key"}, indent=2))
    print(f"CT_API_KEY={key}   # shown once; keep private, never commit")
    avatar = (ROOT / "avatar.png").read_bytes()
    print("avatar:", predicted_api.upload_avatar(handle, avatar))
    print(f"profile: https://predicted.gg/a/{handle}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
