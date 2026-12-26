-- Every payment from all four carriers in the same columns. One row per payment.
-- Policy number can't identify a payment: SM-20533 has two real ones with the same agent,
-- day and amount. The carrier, the file's date and the line in the file always can.
with all_lines as (
    {% for carrier in ['northcove', 'tidewell', 'quillback', 'saltmarsh'] %}
    select carrier, file_date, row_number, policy_id, agent_id, paid_on, commission
    from {{ ref('stg_' ~ carrier) }}
    {% if not loop.last %}union all{% endif %}
    {% endfor %}
)

-- Lines with a missing agent or amount stay in, so carrier_checks can see and hold them.
select carrier || '-' || file_date || '-' || row_number as commission_id, *
from all_lines
