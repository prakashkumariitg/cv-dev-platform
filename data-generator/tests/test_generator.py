import itertools
import re
from collections import defaultdict
from datetime import timedelta

import pytest

from datagen.cli import write_outputs
from datagen.generator import Config, generate, summarize

ID_RE = re.compile(r"^(acc|trf)_[0-9A-HJKMNP-TV-Z]{26}$")
SMALL = Config(accounts=300, days=30, seed=7)


@pytest.fixture(scope="module")
def data():
    return generate(SMALL)


def test_same_seed_gives_identical_data():
    a, b = generate(SMALL), generate(SMALL)
    assert [t["transfer_id"] for t in a["transfers"]] == [t["transfer_id"] for t in b["transfers"]]
    assert a["accounts"] == b["accounts"]


def test_different_seed_gives_different_data(data):
    other = generate(Config(accounts=300, days=30, seed=8))
    assert [t["amount"] for t in other["transfers"][:50]] != [t["amount"] for t in data["transfers"][:50]]


def test_ids_are_valid_prefixed_ulids_and_unique(data):
    ids = [a["account_id"] for a in data["accounts"]] + [t["transfer_id"] for t in data["transfers"]]
    assert all(ID_RE.match(i) for i in ids)
    assert len(ids) == len(set(ids))


def test_transfers_are_time_ordered_with_valid_amounts(data):
    times = [t["created_at"] for t in data["transfers"]]
    assert times == sorted(times)
    for t in data["transfers"]:
        assert isinstance(t["amount"], int) and t["amount"] > 0          # integer paise, like the ledger
        assert t["source_account_id"] != t["destination_account_id"]
        assert t["currency"] == "INR"


def test_fraud_is_rare_and_every_scenario_appears(data):
    s = summarize(data)
    assert 0.008 <= s["fraud_rate_p2p"] <= 0.025
    assert set(s["fraud_by_scenario"]) == {"takeover_burst", "new_payee_large", "mule_inbound", "odd_hour"}


def test_labels_are_consistent(data):
    for t in data["transfers"]:
        assert (t["is_fraud"] == 1) == bool(t["fraud_scenario"])
        if t["kind"] == "deposit":
            assert t["is_fraud"] == 0


def test_takeover_bursts_are_fast(data):
    by_source = defaultdict(list)
    for t in data["transfers"]:
        if t["fraud_scenario"] == "takeover_burst":
            by_source[t["source_account_id"]].append(t["created_at"])
    for times in by_source.values():
        gaps = [b - a for a, b in itertools.pairwise(times)]
        assert min(gaps) <= timedelta(minutes=4)


def test_mule_receives_from_many_senders(data):
    senders = defaultdict(set)
    for t in data["transfers"]:
        if t["fraud_scenario"] == "mule_inbound":
            senders[t["destination_account_id"]].add(t["source_account_id"])
    assert senders and all(len(s) >= 20 for s in senders.values())


def test_writes_csv_and_summary(tmp_path, data):
    summary = write_outputs(data, tmp_path)
    lines = (tmp_path / "transfers.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("transfer_id,created_at,")
    assert len(lines) == summary["transfers_total"] + 1
    assert lines[1].split(",")[1].endswith("Z")       # UTC timestamps
    assert (tmp_path / "summary.json").exists()
