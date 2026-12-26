-- Amounts a carrier confirmed, for lines where it typed something that isn't a number.
select carrier, file_date, row_number, amount
from {{ ref('confirmed_amounts') }}
where saved_on <= date '{{ var("fixes_through") }}'
