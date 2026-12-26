-- Released deposits + disputed + owed by agents = paid to agents, on every payout day.
with money_in as (
    select releases.released_on as payout_date, sum(deposits.amount) as deposits
    from {{ ref('releases') }} as releases
    inner join {{ ref('bank_deposits') }} as deposits using (carrier, file_date)
    group by all
),
disputes as (select payout_date, -sum(disputed) as disputed from {{ ref('payout_lines') }} group by all),
money_out as (select payout_date, sum(paid) as paid, sum(owed) as owed from {{ ref('payouts') }} group by all)

select *
from money_in
full join disputes using (payout_date)
full join money_out using (payout_date)
where coalesce(deposits, 0) + coalesce(disputed, 0) + coalesce(owed, 0) <> coalesce(paid, 0)
