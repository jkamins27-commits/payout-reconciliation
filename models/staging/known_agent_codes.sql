-- Agent codes that had been saved by the time of this run.
select carrier, agent_code, agent_id
from {{ ref('agent_codes') }}
where saved_on <= date '{{ var("fixes_through") }}'
