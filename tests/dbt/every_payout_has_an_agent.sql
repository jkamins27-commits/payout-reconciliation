select payouts.*
from {{ ref('payouts') }} as payouts
left join {{ ref('agents') }} as agents using (agent_id)
where agents.agent_id is null or payouts.paid < 0
