#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from finder.pipeline import load_last_scan, run_scan
from finder.server import serve


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Find Saudi Arabia individuals on LinkedIn and social media who need a software engineer."
    )
    parser.add_argument(
        "command",
        nargs="?",
        default="serve",
        choices=["serve", "scan"],
        help="serve opens the dashboard. scan runs the finder in the terminal.",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.command == "scan":
        payload = run_scan()
        print(json.dumps({k: payload[k] for k in payload if k != "leads"}, indent=2))
        print(f"\nSaved {payload['total']} leads to data/leads.csv")
        for lead in payload["leads"][:12]:
            print(f"- [{lead['score']}] {lead['poster']} | {lead.get('contact') or lead['url']}")
        return

    if not load_last_scan().get("leads"):
        print("No saved results yet. Running the first Saudi Arabia scan...")
        run_scan()
    serve(host=args.host, port=args.port)


if __name__ == "__main__":
    main()
