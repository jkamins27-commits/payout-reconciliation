-- One row per payment line, with Quillback's agent code matched to our agent_id.
-- The name is never used to match: "CHEN M" could be Maya Chen or Marcus Chen.
select
    'quillback' as carrier,
    raw.file_date,
    raw.row_number,
    'QB-' || (raw.line ->> 'num') as policy_id,
    raw.line ->> 'code' as agent_sent,
    codes.agent_id,
    try_cast(raw.line ->> 'date' as date) as paid_on,
    raw.line ->> 'comm' as commission_text,
    try_cast(raw.line ->> 'comm' as decimal(12, 2)) as commission
from {{ source('files', 'raw_quillback') }} as raw
-- A left join keeps a line whose code is unknown, with a blank agent. An inner join would
-- drop the payment without telling anyone. The carrier is part of the match because two
-- carriers can use the same code for different people.
left join {{ ref('known_agent_codes') }} as codes
    on codes.carrier = 'quillback' and codes.agent_code = raw.line ->> 'code'
