# Multi-Carrier Commission Reconciliation

**The bank total matches. Did the right people get paid?**

Four insurance carriers send a file every weekday. One sends CSV, one Excel, one XML and one, unfortunately, a PDF. This pipeline works out what each agent should get paid by 5 PM. A broken file holds up just that carrier.

[Try the six fixes yourself](https://jacksonkamins.com/work/payouts/#simulation) · [Read the case study](https://jacksonkamins.com/work/payouts/write-up/) · [Explore the SQL](https://jacksonkamins.com/work/payouts/sql/)

[![Interactive simulation showing four carrier files flowing into one commission table and then agent payouts](simulation.jpg)](https://jacksonkamins.com/work/payouts/#simulation)

This recreates one part of the payout work I did at Eterna. All carriers, agents, policies and amounts are invented, and none of Eterna’s code or data is here.

## What happened on Friday, March 13?

Three files were on hold in the morning. By 5 PM the team had resolved all three. The surprise was in the fourth file.

Saltmarsh took back $310 on a policy that had only paid $240. The pipeline capped the agent’s clawback at $240 and flagged the other $70 for dispute. That’s why the agents received $70 more than the bank deposits.

| Agent | Paid at 5 PM |
| --- | ---: |
| Ann Park | $1,634.00 |
| Luis Ortega | $940.00 |
| Maya Chen | $1,969.30 |
| **Total** | **$4,543.30** |

**$4,473.30 deposited + $70.00 disputed = $4,543.30 paid.** [See the full run](results/runs.json) or [check the payout tests](tests/pipeline/test_payouts.py).

## How it works

```mermaid
flowchart TD
    A["CSV · Excel · XML · PDF"] --> B["Python loaders → DuckDB"]
    B --> C["dbt staging per carrier"]
    D["Dated corrections"] --> C
    C --> E["Normalize commissions and cap clawbacks"]
    E --> F{"All checks pass for this file?"}
    G["Policy owners and bank deposits"] --> F
    F -->|Yes| H["Release once at 5 PM"]
    F -->|No| I["Hold this carrier and report the reason"]
    I --> D
    H --> J["Agent payouts and daily JSON report"]
```

## Run it locally

Needs Python 3.11 to 3.13. No database to set up.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

That goes through ten days of files, prints who got paid and saves the details in `results/runs.json`.

`python -m pytest` runs the tests. `python run.py check stg_quillback` checks just one model, which is faster if you're only messing with that one.

## Where to start

- `data/files/` has the carrier files, one folder per day (`pipeline/make_files.py` makes them)
- `models/staging/` cleans up each carrier's mess separately
- `models/payouts/` is everything after that. Start with `int_commissions.sql`, then `carrier_checks.sql`
- `seeds/` is agents, policies, bank deposits and any fixes

Each day runs twice, once in the morning to see what broke and again at 5 with that day's fixes in.

**March 13 is the one to look at.** One carrier renamed a column. Another has "360? chk w/ Deb" where a dollar amount should be. There's a new agent code for "CHEN M" and two agents that could be. There are also two payments that look like a duplicate and aren't.

## Why it works this way

Matching the bank isn't enough. You can pay the wrong agent and the total still comes out right, so every payment also gets checked against whoever sold the policy.

The carrier checks are rows in a table, not dbt tests. When a dbt test fails it stops everything downstream, so one bad file would hold up all four carriers. I kept dbt tests for catching my own mistakes.

Clawbacks are the fiddly part (`int_clawbacks.sql`). An agent only gives back what they were actually paid on that policy. Anything past that gets disputed with the carrier.

Nobody edits a carrier's file. Fixes go in `seeds/` with the date they were made. If one comes in late, the money goes out late, and payouts that already went out don't change.

## Limitations

- policies can't move from one agent to another
- if a carrier pays back a dispute, it looks like a brand new payment to the agent
- it keeps track of what agents owe but doesn't collect it
- the files are tiny, so it says nothing about speed
