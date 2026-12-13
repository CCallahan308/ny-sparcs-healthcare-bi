-- Executive trends, statewide. Exported as executive_trends.parquet.
-- Grain: discharge_year (all facilities and payers, redacted included).
-- NULLIF guards: a zero denominator yields NULL, never an error or a zero.

select
    discharge_year,
    count(*) as discharges,
    sum(total_costs) as estimated_cost,
    sum(total_charges) as total_charges,
    sum(coalesce(los_days, 0)) as los_days_sum,
    sum(case when high_severity then 1 else 0 end) as high_severity_discharges,
    sum(case when ed_origin then 1 else 0 end) as ed_origin_discharges,
    sum(case when post_acute then 1 else 0 end) as post_acute_discharges,
    sum(total_costs) / nullif(count(*), 0) as cost_per_discharge,
    sum(total_costs) / nullif(sum(coalesce(los_days, 0)), 0) as cost_per_day,
    cast(sum(coalesce(los_days, 0)) as {{ double_type() }}) / nullif(count(*), 0) as alos,
    cast(sum(case when high_severity then 1 else 0 end) as {{ double_type() }})
        / nullif(count(*), 0) as high_severity_share,
    cast(sum(case when ed_origin then 1 else 0 end) as {{ double_type() }})
        / nullif(count(*), 0) as ed_origin_rate,
    cast(sum(case when post_acute then 1 else 0 end) as {{ double_type() }})
        / nullif(count(*), 0) as post_acute_rate
from {{ ref('int_discharges_enriched') }}
group by discharge_year
