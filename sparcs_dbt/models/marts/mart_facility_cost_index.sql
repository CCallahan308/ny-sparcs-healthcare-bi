-- Case-mix adjusted facility cost index, one calendar year per period.
-- Grain: discharge_year x facility (facilities with at least one qualifying
-- APR-DRG comparison). Same method as src/metrics.compute_facility_benchmarks,
-- which the app still uses for multi-year periods:
--   1. Per facility-DRG: cost per discharge = estimated cost / discharges.
--   2. Benchmark per DRG = median facility cost per discharge among
--      qualifying comparisons (discharges >= min_drg_volume).
--   3. Expected cost = sum over qualifying DRGs of discharges x benchmark.
--   4. Index = qualifying estimated cost / expected cost; NULL when the
--      facility has fewer than min_facility_volume discharges in the year.
-- Not exported to Parquet; it backs the governed cost-index metric.

{% set min_drg = var('min_drg_volume') %}
{% set min_facility = var('min_facility_volume') %}

with facility_drg as (

    select
        discharge_year,
        facility_id,
        facility_name,
        county,
        apr_drg_code,
        discharges,
        estimated_cost,
        los_days_sum,
        high_severity_discharges,
        estimated_cost / discharges as cost_per_discharge
    from {{ ref('mart_facility_drg_benchmarks') }}
    where discharges > 0

),

qualifying as (

    select
        *,
        {{ median_over('cost_per_discharge', 'discharge_year, apr_drg_code') }}
            as benchmark_cost_per_discharge
    from facility_drg
    where discharges >= {{ min_drg }}

),

indexed as (

    select
        discharge_year,
        facility_id,
        count(distinct apr_drg_code) as qualifying_drgs,
        sum(discharges) as qualifying_discharges,
        sum(estimated_cost) as estimated_cost,
        sum(discharges * benchmark_cost_per_discharge) as expected_benchmark_cost,
        sum(los_days_sum) as los_days_sum,
        sum(high_severity_discharges) as high_severity_discharges
    from qualifying
    group by discharge_year, facility_id

),

totals as (

    select
        discharge_year,
        facility_id,
        max(facility_name) as facility_name,
        max(county) as county,
        sum(discharges) as total_discharges,
        sum(case when discharges < {{ min_drg }} then 1 else 0 end) as suppressed_drg_comparisons
    from facility_drg
    group by discharge_year, facility_id

),

scored as (

    select
        t.discharge_year,
        t.facility_id,
        t.facility_name,
        t.county,
        t.total_discharges,
        i.qualifying_discharges,
        i.qualifying_drgs,
        t.suppressed_drg_comparisons,
        i.estimated_cost,
        i.expected_benchmark_cost,
        case
            when t.total_discharges < {{ min_facility }} then null
            else i.estimated_cost / nullif(i.expected_benchmark_cost, 0)
        end as cost_index,
        case
            when t.total_discharges < {{ min_facility }} then 'suppressed_low_volume'
            else 'ok'
        end as status,
        cast(i.los_days_sum as {{ double_type() }}) / nullif(i.qualifying_discharges, 0) as alos,
        cast(i.high_severity_discharges as {{ double_type() }})
            / nullif(i.qualifying_discharges, 0) as high_severity_share
    from totals as t
    inner join indexed as i
        on t.discharge_year = i.discharge_year
        and t.facility_id = i.facility_id

),

ranked as (

    -- Percentile among indexed facilities in the year, average rank for ties
    -- (same as pandas rank(method='average', pct=True) * 100). Average rank
    -- = (lowest rank + highest rank) / 2 for a tie group. Built from two
    -- rank() calls because BigQuery cannot partition by a FLOAT64 value.
    select
        discharge_year,
        facility_id,
        rank() over (partition by discharge_year order by cost_index asc) as low_rank,
        count(*) over (partition by discharge_year)
            - rank() over (partition by discharge_year order by cost_index desc) + 1 as high_rank,
        count(*) over (partition by discharge_year) as indexed_facilities
    from scored
    where cost_index is not null

)

select
    s.*,
    round(100 * ((r.low_rank + r.high_rank) / 2.0) / r.indexed_facilities, 1)
        as cost_index_percentile,
    -- Cost of indexed facilities only, so the governed metric excludes
    -- low-volume facilities without a query-time filter.
    case when s.status = 'ok' then s.estimated_cost end as indexed_estimated_cost,
    case when s.status = 'ok' then s.expected_benchmark_cost end as indexed_expected_cost
from scored as s
left join ranked as r
    on s.discharge_year = r.discharge_year
    and s.facility_id = r.facility_id
