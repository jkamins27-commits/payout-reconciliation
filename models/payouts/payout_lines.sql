-- One row per released payment, so any payout can be traced back to a line in a file.
select
    releases.released_on as payout_date,
    payments.carrier,
    payments.file_date,
    payments.row_number,
    payments.policy_id,
    payments.agent_id,
    coalesce(split.agent_share, payments.commission) as amount,
    coalesce(split.disputed, 0) as disputed
from {{ ref('int_commissions') }} as payments
inner join {{ ref('releases') }} as releases using (carrier, file_date)
left join {{ ref('int_clawbacks') }} as split using (commission_id)
