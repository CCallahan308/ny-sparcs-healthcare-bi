-- Facility x APR-DRG benchmark detail. Exported as facility_drg_benchmarks.parquet.
-- Grain: discharge_year x facility x APR-DRG (redacted facilities and blank
-- DRG codes excluded). Feeds the case-mix adjusted cost index.

select
    discharge_year,
    facility_id,
    facility_name,
    county,
    apr_drg_code,
    apr_drg_description,
    count(*) as discharges,
    sum(total_costs) as estimated_cost,
    sum(coalesce(los_days, 0)) as los_days_sum,
    sum(case when high_severity then 1 else 0 end) as high_severity_discharges
from {{ ref('int_discharges_enriched') }}
where not facility_redacted
  and apr_drg_code is not null
  and trim(apr_drg_code) <> ''
group by
    discharge_year,
    facility_id,
    facility_name,
    county,
    apr_drg_code,
    apr_drg_description
