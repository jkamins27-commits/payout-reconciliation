-- Which column holds the commission, and the first file it applies to.
select carrier, column_name, first_file_date
from {{ ref('commission_columns') }}
where saved_on <= date '{{ var("fixes_through") }}'
