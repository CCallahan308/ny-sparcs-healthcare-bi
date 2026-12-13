-- Facility benchmarks, base aggregates. Exported as facility_benchmarks.parquet.
-- Grain: discharge_year x facility (redacted-facility records excluded).

select
    discharge_year,
    facility_id,
    facility_name,
    county,
    count(*) as discharges,
    sum(total_costs) as estimated_cost,
    sum(coalesce(los_days, 0)) as los_days_sum,
    sum(case when high_severity then 1 else 0 end) as high_severity_discharges,
    sum(total_costs) / nullif(count(*), 0) as cost_per_discharge,
    cast(sum(coalesce(los_days, 0)) as {{ double_type() }}) / nullif(count(*), 0) as alos,
    cast(sum(case when high_severity then 1 else 0 end) as {{ double_type() }})
        / nullif(count(*), 0) as high_severity_share
from {{ ref('int_discharges_enriched') }}
where not facility_redacted
group by
    discharge_year,
    facility_id,
    facility_name,
    county
