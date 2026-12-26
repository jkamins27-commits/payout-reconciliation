-- One row per payment line. The balance and subtotal lines have no policy, so they are left out.
-- Birth years stay in the raw table. Payouts don't need them.
select
    'saltmarsh' as carrier,
    raw.file_date,
    raw.row_number,
    raw.line ->> 'policy' as policy_id,
    raw.line ->> 'agent' as agent_sent,
    agents.agent_id,
    cast(try_strptime((raw.line ->> 'date') || ' ' || year(raw.file_date), '%b %d %Y') as date) as paid_on,
    raw.line ->> 'amount' as commission_text,
    -- (310.00) means 310.00 was taken back.
    try_cast(replace(replace(replace(raw.line ->> 'amount', ',', ''), '(', '-'), ')', '') as decimal(12, 2)) as commission
from {{ source('files', 'raw_saltmarsh') }} as raw
left join {{ ref('agents') }} as agents on agents.agent_name = raw.line ->> 'agent'
where raw.line ->> 'policy' is not null
