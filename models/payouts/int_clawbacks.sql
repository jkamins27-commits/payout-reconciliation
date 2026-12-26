-- One row per clawback, split into what the agent returns and what is disputed.
--
-- An agent can't return more than they still hold from the policy, so what they hold never
-- goes below zero. A plain running total gets this wrong. Take +100, -150, +60, -60:
--
--   line      running total   lowest so far   agent holds
--   +100           100             0              100
--   -150           -50           -50                0     50 is disputed
--    +60            10           -50               60     the new 60 is theirs in full
--    -60           -50           -50                0
--
-- What the agent holds = running total - lowest running total so far (or zero).
with running as (
    select *, sum(commission) over so_far as running_total
    from {{ ref('int_commissions') }}
    window so_far as (partition by policy_id order by file_date, row_number)
),

balances as (
    select *, running_total - least(0, min(running_total) over so_far) as agent_holds
    from running
    window so_far as (partition by policy_id order by file_date, row_number)
),

steps as (
    select *, coalesce(lag(agent_holds) over so_far, 0) as paid_before
    from balances
    window so_far as (partition by policy_id order by file_date, row_number)
)

select
    commission_id,
    policy_id,
    commission as clawed_back,
    paid_before,
    greatest(commission, -paid_before) as agent_share,
    commission - greatest(commission, -paid_before) as disputed
from steps
where commission < 0
