# Payout reconciliation

Four insurance carriers send a commission file every weekday, each in its own format.
This project turns them into one correct payout per agent by 5 PM. A carrier whose file
fails a check is held, and the others still pay.

**Every carrier, agent, policy and amount here is invented.** No code, file layout or rule
comes from a past employer.

## Run it

You need Python 3.11 to 3.13. There is no server, account or password.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

`python run.py` pays all ten days from the start, prints each payout, and writes
`results/runs.json`. Running it again gives the same answer.

## How it works

| Step | Table | One row is |
| --- | --- | --- |
| 1 | `raw_` (one per carrier) | One line of a file, exactly as sent |
| 2 | `stg_` (one per carrier) | One payment line, with clean names, dates and numbers |
| 3 | `int_commissions` | One payment, from any carrier |
| 4 | `int_clawbacks` | One clawback, split between the agent and a dispute |
| 5 | `carrier_checks` | One check for one carrier on one day |
| 6 | `releases` | One carrier's file for one day, and the day it was allowed to pay |
| 7 | `payout_lines`, `payouts` | One released payment, then one agent on one day |

Each day runs twice. The first run uses only the fixes saved before that day, which shows
what broke. The second is the 5 PM run. It adds that day's fixes and releases the money.

## Decisions

- **Carrier checks are rows, not dbt tests.** A failed dbt test stops every table after it,
  which would hold all four carriers because of one bad file. dbt tests are kept for
  mistakes in this project's own code, where stopping everything is right.
- **Matching the bank is not enough.** Money can go to the wrong agent and still add up. So
  every payment is also matched to the agent who sold the policy.
- **A clawback stops at what the policy paid.** The agent returns no more than they still
  hold from it, and the rest is disputed with the carrier.
- **Fixes are data.** New agent codes, confirmed amounts and renamed columns are rows in
  `seeds/` with the date they were saved. Nobody edits a carrier's file.
- **Payouts already sent never change.** A file fixed late pays on the later day, once.

## The planted problems

| Day | Carrier | Problem |
| --- | --- | --- |
| March 13 | Northcove Life (CSV) | The commission column is renamed, next to a new premium column |
| March 13 | Tidewell Mutual (XLSX) | "360? chk w/ Deb" typed where a number goes |
| March 13 | Quillback Insurance (XML) | An agent code nobody has seen, with a name that fits two people |
| March 13 | Saltmarsh Life (PDF) | $310 taken back on a policy that paid $240 |
| March 13 | Saltmarsh Life (PDF) | Two real payments that look like a duplicate |
| Every day | Saltmarsh Life (PDF) | Balances, subtotals and birth years mixed in with the payments |
| March 18 | Quillback Insurance (XML) | A second code for an agent who already has one |

## Tests

```sh
python run.py check stg_quillback    # one model against worked examples
python -m pytest                     # files, loaders and the whole pipeline
```

## Limits

- An amount an agent owes is recorded. Collecting it happens outside this project.
- Money a carrier returns after a dispute would be read as a new payment to the agent.
- A policy belongs to one agent for its whole life.
- The files are small enough to check by hand. This does not show performance at scale.
