-- Executive KPI base aggregate. Exported as executive_kpis.parquet.
-- Grain: discharge_year x facility x county x service line (APR-MDC) x payer class.
-- Measures are additive; page-level KPIs derive from these sums.

select
    discharge_year,
    facility_id,
    facility_name,
    county,
    facility_redacted,
    mdc_code,
    mdc_description,
    payer_class,
    count(*) as discharges,
    sum(total_costs) as estimated_cost,
    sum(total_charges) as total_charges,
    sum(coalesce(los_days, 0)) as los_days_sum,
    sum(case when high_severity then 1 else 0 end) as high_severity_discharges,
    sum(case when ed_origin then 1 else 0 end) as ed_origin_discharges,
    sum(case when post_acute then 1 else 0 end) as post_acute_discharges,
    sum(case when los_capped then 1 else 0 end) as los_capped_discharges
from {{ ref('int_discharges_enriched') }}
group by
    discharge_year,
    facility_id,
    facility_name,
    county,
    facility_redacted,
    mdc_code,
    mdc_description,
    payer_class
