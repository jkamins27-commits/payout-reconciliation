-- One row per payment line. Northcove renamed its commission column on March 13,
-- so each file uses the newest column name that applies to its date.
select
    'northcove' as carrier,
    raw.file_date,
    raw.row_number,
    'NC-' || ltrim(raw.line ->> 'POL_NO', '0') as policy_id,
    raw.line ->> 'WRITING_AGT' as agent_sent,
    try_cast(raw.line ->> 'WRITING_AGT' as integer) as agent_id,
    cast(try_strptime(raw.line ->> 'PAID_DT', '%m/%d/%Y') as date) as paid_on,
    raw.line ->> known.column_name as commission_text,
    try_cast(raw.line ->> known.column_name as decimal(12, 2)) as commission
from {{ source('files', 'raw_northcove') }} as raw
left join {{ ref('known_columns') }} as known
    on known.carrier = 'northcove' and known.first_file_date <= raw.file_date
qualify row_number() over (partition by raw.file_date, raw.row_number order by known.first_file_date desc) = 1
