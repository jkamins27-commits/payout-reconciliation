-- One row per payment line. A typed note is not turned into a number.
-- It stays blank until Tidewell confirms the amount.
select
    'tidewell' as carrier,
    raw.file_date,
    raw.row_number,
    raw.line ->> 'Policy' as policy_id,
    raw.line ->> 'Producer' as agent_sent,
    agents.agent_id,
    -- Excel stores a date as the number of days since December 30, 1899.
    date '1899-12-30' + try_cast(raw.line ->> 'Paid' as integer) as paid_on,
    raw.line ->> 'Commission' as commission_text,
    coalesce(known.amount, try_cast(raw.line ->> 'Commission' as decimal(12, 2))) as commission
from {{ source('files', 'raw_tidewell') }} as raw
left join {{ ref('agents') }} as agents on agents.producer_name = raw.line ->> 'Producer'
left join {{ ref('known_amounts') }} as known
    on known.carrier = 'tidewell' and known.file_date = raw.file_date and known.row_number = raw.row_number
