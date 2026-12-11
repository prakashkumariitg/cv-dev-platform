"""Command line: python -m datagen --accounts 2000 --days 60 --seed 42 --out output/"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from datagen.generator import Config, generate, summarize

TRANSFER_COLUMNS = ["transfer_id", "created_at", "source_account_id", "destination_account_id", "amount",
                    "currency", "kind", "is_fraud", "fraud_scenario"]
ACCOUNT_COLUMNS = ["account_id", "owner_name", "type", "typical_amount", "daily_rate", "active_start_hour",
                   "active_end_hour"]


def write_outputs(data: dict, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "accounts.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=ACCOUNT_COLUMNS)
        w.writeheader()
        w.writerows(data["accounts"])
    with open(out / "transfers.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TRANSFER_COLUMNS, extrasaction="ignore")
        w.writeheader()
        for t in data["transfers"]:
            w.writerow({**t, "created_at": t["created_at"].isoformat(timespec="milliseconds").replace("+00:00", "Z")})
    summary = summarize(data)
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic P2P transfers with labelled fraud.")
    parser.add_argument("--accounts", type=int, default=Config.accounts)
    parser.add_argument("--days", type=int, default=Config.days)
    parser.add_argument("--start", default=Config.start, help="UTC start date, YYYY-MM-DD")
    parser.add_argument("--seed", type=int, default=Config.seed)
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args(argv)

    cfg = Config(accounts=args.accounts, days=args.days, start=args.start, seed=args.seed)
    summary = write_outputs(generate(cfg), args.out)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
