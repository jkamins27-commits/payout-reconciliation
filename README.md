# payout-reconciliation

Four insurance carriers each send a commission file every weekday. One is a CSV, one is Excel, one is XML and one, unfortunately, is a PDF. This reads all four and figures out what each agent should get paid by 5 PM. If one carrier's file is broken, that carrier waits and everybody else still gets paid.

It's all made up: the carriers, agents, policies and dollar amounts. None of the code, file layouts or rules come from anywhere I've worked.

If you'd rather click around than read SQL, there's a version of one bad day here: https://jacksonkamins.com/work/payouts/

## running it

Needs Python 3.11 to 3.13. No database to set up.

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

That goes through ten days of files, prints who got paid and saves the details in `results/runs.json`.

`python -m pytest` runs the tests. `python run.py check stg_quillback` checks just one model, which is faster if you're only messing with that one.

## where things are

- `data/files/` has the carrier files, one folder per day (`pipeline/make_files.py` makes them)
- `models/staging/` cleans up each carrier's mess separately
- `models/payouts/` is everything after that. Start with `int_commissions.sql`, then `carrier_checks.sql`
- `seeds/` is agents, policies, bank deposits and any fixes

Each day runs twice, once in the morning to see what broke and again at 5 with that day's fixes in.

**March 13 is the one to look at.** One carrier renamed a column. Another has "360? chk w/ Deb" where a dollar amount should be. There's a new agent code for "CHEN M" and two agents that could be. And a carrier takes back $310 on a policy that only ever paid $240. There are also two payments that look like a duplicate and aren't.

## why it works this way

Matching the bank isn't enough. You can pay the wrong agent and the total still comes out right, so every payment also gets checked against whoever sold the policy.

The carrier checks are rows in a table, not dbt tests. When a dbt test fails it stops everything downstream, so one bad file would hold up all four carriers. I kept dbt tests for catching my own mistakes.

Clawbacks are the fiddly part (`int_clawbacks.sql`). An agent only gives back what they were actually paid on that policy. Anything past that gets disputed with the carrier.

Nobody edits a carrier's file. Fixes go in `seeds/` with the date they were made. If one comes in late, the money goes out late, and payouts that already went out don't change.

## what it doesn't do

- policies can't move from one agent to another
- if a carrier pays back a dispute, it looks like a brand new payment to the agent
- it keeps track of what agents owe but doesn't collect it
- the files are tiny, so it says nothing about speed
