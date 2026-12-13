-- Payer exposure. Exported as payer_exposure.parquet.
-- Grain: discharge_year x facility x county x payer class.
-- Exposure only (share of discharges and estimated cost), not reimbursement.

select
    discharge_year,
    facility_id,
    facility_name,
    county,
    payer_class,
    count(*) as discharges,
    sum(total_costs) as estimated_cost
from {{ ref('int_discharges_enriched') }}
group by
    discharge_year,
    facility_id,
    facility_name,
    county,
    payer_class
