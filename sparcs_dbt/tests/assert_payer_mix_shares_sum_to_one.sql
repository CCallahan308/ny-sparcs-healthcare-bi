-- Payer mix shares in each year must sum to 1 (no payer dropped or doubled).
select discharge_year, sum(payer_discharge_share) as total_share
from {{ ref('fct_payer_mix') }}
group by discharge_year
having abs(sum(payer_discharge_share) - 1) > 0.000001
