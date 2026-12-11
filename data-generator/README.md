# Synthetic data generator

Generates accounts and person-to-person transfers with **labelled fraud scenarios**. The same data is used by the
ledger (demo data), the fraud model (training/testing) and the agent evals.

The approach is adapted from the simulator in the free *Reproducible Machine Learning for Credit Card Fraud Detection*
handbook (Le Borgne et al.): give every customer a spending profile, simulate normal activity day by day, then inject
fraud with explicit, named scenarios. "Terminals" become recipient accounts, because the ledger moves money between
accounts.

## Fraud scenarios

| `fraud_scenario` | What happens | Signal the model should learn |
|---|---|---|
| `takeover_burst` | A thief sends 5–12 transfers within minutes to unknown recipients | Velocity (transfers in last 5 min / 1 h) |
| `new_payee_large` | One transfer 6–20× the sender's usual amount to someone never paid before | New payee + amount vs. sender's usual |
| `mule_inbound` | One account receives from 20–50 unrelated senders within 4 days | Distinct senders to the recipient recently |
| `odd_hour` | A daytime-only sender transfers at 1–4 a.m. to a new recipient | Hour unusual for this sender |

Normal data deliberately includes some legitimate late-night transfers, large purchases and new payees, so no single
rule catches all fraud and the model has to combine signals.

## Usage

```bash
pip install -e ".[dev]"
python -m datagen --accounts 2000 --days 60 --seed 42 --out output
pytest
```

Same seed → byte-identical data. `output/` is git-ignored (regenerate instead of committing ~25 MB).

## Output (default run)

| File | Contents |
|---|---|
| `accounts.csv` | 2,001 accounts: 1 system account (external funding) + 2,000 users with their profiles |
| `transfers.csv` | 183,659 transfers, time-ordered: 18,000 deposits + 165,659 P2P, of which 1,962 fraud (**1.18%**) |
| `summary.json` | Counts per scenario and the config used |

Columns of `transfers.csv`: `transfer_id, created_at (UTC), source_account_id, destination_account_id, amount (paise),
currency, kind (deposit|p2p), is_fraud, fraud_scenario`. IDs are valid prefixed ULIDs, so rows load straight into
the ledger.

Default-run fraud counts: takeover_burst 613, new_payee_large 560, mule_inbound 549, odd_hour 240.

**Use a time-based split** for model training (e.g. train on the first 45 days, test on the last 15), never a random
split.
