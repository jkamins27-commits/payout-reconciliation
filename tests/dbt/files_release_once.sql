select carrier, file_date from {{ ref('releases') }} group by all having count(*) > 1
