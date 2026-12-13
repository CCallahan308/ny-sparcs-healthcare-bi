-- Service line summary. Exported as service_line_summary.parquet.
-- Grain: discharge_year x service line (APR-MDC) x APR-DRG.

select
    discharge_year,
    mdc_code,
    mdc_description,
    apr_drg_code,
    apr_drg_description,
    count(*) as discharges,
    sum(total_costs) as estimated_cost,
    sum(coalesce(los_days, 0)) as los_days_sum,
    sum(case when high_severity then 1 else 0 end) as high_severity_discharges,
    sum(total_costs) / nullif(count(*), 0) as cost_per_discharge,
    cast(sum(coalesce(los_days, 0)) as {{ double_type() }}) / nullif(count(*), 0) as alos
from {{ ref('int_discharges_enriched') }}
group by
    discharge_year,
    mdc_code,
    mdc_description,
    apr_drg_code,
    apr_drg_description
