-- One row per agent per day. Nobody is paid below zero. Anything an agent owes is recorded,
-- and collecting it happens outside this project.
select
    payout_date,
    agent_id,
    greatest(sum(amount), 0) as paid,
    greatest(-sum(amount), 0) as owed
from {{ ref('payout_lines') }}
group by payout_date, agent_id
