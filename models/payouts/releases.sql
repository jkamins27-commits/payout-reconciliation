-- The day each carrier's file was allowed to pay. Rows are added and never changed,
-- so a file fixed late pays on the later day and never pays twice.
{{ config(materialized='incremental') }}

select carrier, file_date, date '{{ var("run_date") }}' as released_on
from {{ ref('carrier_checks') }}
where {{ var('pay') }}
{% if is_incremental() %}
    and (carrier, file_date) not in (select (carrier, file_date) from {{ this }})
{% endif %}
group by carrier, file_date
having bool_and(passed)
