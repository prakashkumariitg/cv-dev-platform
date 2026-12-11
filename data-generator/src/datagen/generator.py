"""Generate accounts and P2P transfers with four labelled fraud scenarios.

Approach adapted from the Fraud Detection Handbook simulator (Le Borgne et al.): give each customer a spending
profile, simulate normal activity day by day, then inject fraud with explicit, named scenarios. Here "terminals"
become recipient accounts, because the ledger moves money between accounts.

Fraud scenarios (label column `fraud_scenario`):
  takeover_burst   - a thief sends 5-12 transfers within minutes to unknown recipients
  new_payee_large  - one transfer far above the sender's usual amount to someone never paid before
  mule_inbound     - one "mule" account receives money from many unrelated senders within a few days
  odd_hour         - a daytime-only sender transfers money at 1-4 a.m. to a new recipient
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta

import numpy as np

from datagen.ids import prefixed

FIRST_NAMES = ["Aarav", "Asha", "Ravi", "Meena", "Vikram", "Priya", "Arjun", "Kavya", "Rohan", "Neha", "Karan",
               "Ananya", "Sahil", "Isha", "Rahul", "Pooja", "Aditya", "Sneha", "Nikhil", "Divya"]
LAST_NAMES = ["Verma", "Kumar", "Sharma", "Gupta", "Singh", "Iyer", "Das", "Patel", "Reddy", "Nair", "Bose",
              "Mehta", "Joshi", "Rao", "Khan", "Mishra"]

MIN_AMOUNT = 100            # ₹1.00 in paise
MAX_AMOUNT = 10_000_000     # ₹1,00,000.00 in paise


@dataclass(frozen=True)
class Config:
    accounts: int = 2000
    days: int = 60
    start: str = "2026-09-01"
    seed: int = 42
    # Fraud events per 1,000 accounts per 30 days (scaled to the run's size).
    takeover_events: float = 18.0
    new_payee_large_events: float = 140.0
    mule_accounts: float = 4.0
    odd_hour_events: float = 60.0


@dataclass
class Profile:
    account_id: str
    owner_name: str
    typical_amount: int          # paise
    daily_rate: float            # expected transfers per day
    active_start_hour: int
    active_end_hour: int
    regular_payees: list[int] = field(default_factory=list)  # indexes into the account list


def _scaled(per_1000_per_30d: float, cfg: Config) -> int:
    return max(1, round(per_1000_per_30d * cfg.accounts / 1000 * cfg.days / 30))


def _clip_amount(value: float) -> int:
    return int(min(MAX_AMOUNT, max(MIN_AMOUNT, round(value))))


def generate(cfg: Config) -> dict:
    rng = np.random.default_rng(cfg.seed)
    start = datetime.fromisoformat(cfg.start).replace(tzinfo=UTC)
    start_ms = int(start.timestamp() * 1000)

    # ---- Accounts and profiles -------------------------------------------------------------------------------
    funding_id = prefixed("acc", start_ms, rng)
    profiles: list[Profile] = []
    for _ in range(cfg.accounts):
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        typical = _clip_amount(rng.lognormal(mean=np.log(80_000), sigma=0.8))   # median about ₹800
        start_hour = int(rng.integers(7, 11))
        profiles.append(Profile(
            account_id=prefixed("acc", start_ms, rng),
            owner_name=name,
            typical_amount=typical,
            daily_rate=float(rng.uniform(0.2, 2.5)),
            active_start_hour=start_hour,
            active_end_hour=int(rng.integers(19, 24)),
        ))
    n = len(profiles)
    for i, p in enumerate(profiles):
        k = int(rng.integers(2, 7))
        candidates = rng.choice(n - 1, size=k, replace=False)
        p.regular_payees = [int(c if c < i else c + 1) for c in candidates]   # never yourself

    rows: list[dict] = []

    def add(ts: datetime, src: str, dst: str, amount: int, kind: str, scenario: str = "") -> None:
        rows.append({
            "created_at": ts,
            "source_account_id": src,
            "destination_account_id": dst,
            "amount": amount,
            "kind": kind,
            "is_fraud": 1 if scenario else 0,
            "fraud_scenario": scenario,
        })

    def random_other(i: int) -> int:
        j = int(rng.integers(0, n - 1))
        return j if j < i else j + 1

    def new_payee(i: int) -> int:
        known = set(profiles[i].regular_payees)
        while True:
            j = random_other(i)
            if j not in known:
                return j

    # ---- Funding: money enters from the system account, so replaying into the ledger never overdraws ---------
    for p in profiles:
        add(start, funding_id, p.account_id, _clip_amount(p.typical_amount * 60), "deposit")
        for week in range(1, cfg.days // 7 + 1):
            add(start + timedelta(days=7 * week, hours=6), funding_id, p.account_id,
                _clip_amount(p.typical_amount * 12), "deposit")

    # ---- Normal activity ---------------------------------------------------------------------------------------
    for day in range(cfg.days):
        day_start = start + timedelta(days=day)
        for i, p in enumerate(profiles):
            for _ in range(int(rng.poisson(p.daily_rate))):
                if rng.random() < 0.97:
                    hour = rng.uniform(p.active_start_hour, p.active_end_hour)
                else:   # occasional legitimate late/early transfer, so "odd hour" alone isn't a perfect signal
                    hour = rng.uniform(0, 24)
                ts = day_start + timedelta(hours=float(hour))
                payee = int(rng.choice(p.regular_payees)) if rng.random() < 0.85 else random_other(i)
                amount = _clip_amount(rng.lognormal(np.log(p.typical_amount), 0.5))
                if rng.random() < 0.01:   # occasional legitimate big purchase, so "large amount" alone isn't perfect
                    amount = _clip_amount(amount * rng.uniform(4, 10))
                add(ts, p.account_id, profiles[payee].account_id, amount, "p2p")

    def random_time(margin_days: int = 0) -> datetime:
        day = int(rng.integers(0, cfg.days - margin_days))
        return start + timedelta(days=day, hours=float(rng.uniform(0, 24)))

    # ---- Scenario 1: account takeover burst ----------------------------------------------------------------------
    for _ in range(_scaled(cfg.takeover_events, cfg)):
        i = int(rng.integers(0, n))
        p = profiles[i]
        ts = random_time()
        for _ in range(int(rng.integers(5, 13))):
            ts += timedelta(minutes=float(rng.uniform(0.5, 4)))
            add(ts, p.account_id, profiles[new_payee(i)].account_id,
                _clip_amount(p.typical_amount * rng.uniform(0.8, 3)), "p2p", "takeover_burst")

    # ---- Scenario 2: new payee, large amount -----------------------------------------------------------------------
    for _ in range(_scaled(cfg.new_payee_large_events, cfg)):
        i = int(rng.integers(0, n))
        p = profiles[i]
        day = int(rng.integers(0, cfg.days))
        ts = start + timedelta(days=day, hours=float(rng.uniform(p.active_start_hour, p.active_end_hour)))
        add(ts, p.account_id, profiles[new_payee(i)].account_id,
            _clip_amount(p.typical_amount * rng.uniform(6, 20)), "p2p", "new_payee_large")

    # ---- Scenario 3: mule accounts receiving from many unrelated senders -----------------------------------------
    for _ in range(_scaled(cfg.mule_accounts, cfg)):
        mule = int(rng.integers(0, n))
        window_start = random_time(margin_days=5)
        senders = rng.choice([j for j in range(n) if j != mule], size=int(rng.integers(20, 51)), replace=False)
        for s in senders:
            ts = window_start + timedelta(hours=float(rng.uniform(0, 96)))
            add(ts, profiles[int(s)].account_id, profiles[mule].account_id,
                _clip_amount(rng.uniform(150_000, 1_500_000)), "p2p", "mule_inbound")

    # ---- Scenario 4: odd-hour transfers from daytime-only senders ---------------------------------------------------
    for _ in range(_scaled(cfg.odd_hour_events, cfg)):
        i = int(rng.integers(0, n))
        p = profiles[i]
        day = int(rng.integers(0, cfg.days))
        ts = start + timedelta(days=day, hours=float(rng.uniform(1, 4)))
        add(ts, p.account_id, profiles[new_payee(i)].account_id,
            _clip_amount(p.typical_amount * rng.uniform(1, 4)), "p2p", "odd_hour")

    # ---- Order by time and assign time-sortable transfer IDs ---------------------------------------------------------
    rows.sort(key=lambda r: r["created_at"])
    for r in rows:
        ts_ms = int(r["created_at"].timestamp() * 1000)
        r["transfer_id"] = prefixed("trf", ts_ms, rng)
        r["currency"] = "INR"

    accounts = [{
        "account_id": funding_id, "owner_name": "External funding", "type": "system",
        "typical_amount": "", "daily_rate": "", "active_start_hour": "", "active_end_hour": "",
    }] + [{
        "account_id": p.account_id, "owner_name": p.owner_name, "type": "user",
        "typical_amount": p.typical_amount, "daily_rate": round(p.daily_rate, 3),
        "active_start_hour": p.active_start_hour, "active_end_hour": p.active_end_hour,
    } for p in profiles]

    return {"config": asdict(cfg), "accounts": accounts, "transfers": rows}


def summarize(data: dict) -> dict:
    transfers = data["transfers"]
    p2p = [t for t in transfers if t["kind"] == "p2p"]
    fraud = [t for t in p2p if t["is_fraud"]]
    by_scenario: dict[str, int] = {}
    for t in fraud:
        by_scenario[t["fraud_scenario"]] = by_scenario.get(t["fraud_scenario"], 0) + 1
    return {
        "config": data["config"],
        "accounts": len(data["accounts"]),
        "transfers_total": len(transfers),
        "deposits": len(transfers) - len(p2p),
        "p2p_transfers": len(p2p),
        "fraud_transfers": len(fraud),
        "fraud_rate_p2p": round(len(fraud) / len(p2p), 4) if p2p else 0.0,
        "fraud_by_scenario": dict(sorted(by_scenario.items())),
        "first_transfer_at": transfers[0]["created_at"].isoformat() if transfers else None,
        "last_transfer_at": transfers[-1]["created_at"].isoformat() if transfers else None,
    }
