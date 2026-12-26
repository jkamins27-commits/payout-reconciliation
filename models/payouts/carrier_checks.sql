-- One row per check, per carrier, per day. A failed check holds that carrier and nobody else.
-- These are rows, not dbt tests, because a failed dbt test would stop all four carriers.
with lines as (
    {% for carrier in ['northcove', 'tidewell', 'quillback', 'saltmarsh'] %}
    select carrier, file_date, row_number, policy_id, agent_sent, agent_id, commission_text, commission
    from {{ ref('stg_' ~ carrier) }}
    {% if not loop.last %}union all{% endif %}
    {% endfor %}
),

expected as (
    select carrier, file_date, amount as deposit
    from {{ ref('bank_deposits') }}
    where file_date <= date '{{ var("run_date") }}'
),

files as (
    select
        expected.carrier,
        expected.file_date,
        expected.deposit,
        count(lines.row_number) as line_count,
        count(*) filter (where lines.row_number is not null and lines.commission_text is null) as no_column,
        coalesce(sum(lines.commission), 0) as total,
        min(lines.commission_text) filter (where lines.commission is null) as not_a_number,
        min(lines.agent_sent || ' on ' || lines.policy_id)
            filter (where lines.row_number is not null and lines.agent_id is distinct from policies.agent_id) as wrong_agent
    from expected
    left join lines using (carrier, file_date)
    left join {{ ref('policies') }} as policies on policies.policy_id = lines.policy_id
    group by all
),

combined as (
    select carrier, file_date, count(*) as line_count, coalesce(sum(commission), 0) as total
    from {{ ref('int_commissions') }}
    group by all
),

clawbacks as (
    select
        payments.carrier,
        payments.file_date,
        min(payments.policy_id) filter (
            where split.commission_id is null
            or split.agent_share > 0
            or split.disputed > 0
            or -split.agent_share > split.paid_before
            or split.agent_share + split.disputed <> payments.commission
        ) as bad_policy
    from {{ ref('int_commissions') }} as payments
    left join {{ ref('int_clawbacks') }} as split using (commission_id)
    where payments.commission < 0
    group by all
),

checks as (
    select carrier, file_date, 1 as check_order, 'The commission column is in the file' as check_name,
        line_count > 0 and no_column = 0 as passed,
        case when line_count = 0 then 'No payment lines were read' else 'The commission column is missing' end as reason
    from files
    union all
    select carrier, file_date, 2, 'Every amount is a number', not_a_number is null,
        'Not a number: ' || not_a_number
    from files
    union all
    select carrier, file_date, 3, 'Every agent is known and sold the policy', wrong_agent is null,
        'Wrong or unknown agent: ' || wrong_agent
    from files
    union all
    select carrier, file_date, 4, 'The total matches the bank deposit', total = deposit,
        'The file adds up to $' || total || ' and the bank received $' || deposit
    from files
    union all
    select files.carrier, files.file_date, 5, 'Every line reaches the combined table',
        files.line_count = coalesce(combined.line_count, 0) and files.total = coalesce(combined.total, 0),
        files.line_count || ' lines in the file, ' || coalesce(combined.line_count, 0) || ' in the combined table'
    from files left join combined using (carrier, file_date)
    union all
    select files.carrier, files.file_date, 6, 'No agent returns more than the policy paid', clawbacks.bad_policy is null,
        'Clawback not settled on ' || clawbacks.bad_policy
    from files left join clawbacks using (carrier, file_date)
)

select carrier, file_date, check_order, check_name, passed, case when not passed then reason end as reason
from checks
