-- Process control series. Exported as process_control_series.parquet.
-- Grain: metric x series x discharge_year, stored as numerator, denominator
-- and value so XmR limits (computed in Python, src/control_charts.py) can be
-- recomputed independently. Numerators are cast to double in every branch
-- so the UNION ALL has one type on both DuckDB and BigQuery. Missing LOS contributes zero days but stays in
-- the denominator (documented ALOS rule).

with discharges as (

    select * from {{ ref('int_discharges_enriched') }}

),

statewide as (

    select 'alos' as metric, 'statewide' as series_id, 'Statewide' as series_label,
        discharge_year,
        cast(sum(coalesce(los_days, 0)) as {{ double_type() }}) as numerator,
        count(*) as denominator
    from discharges group by discharge_year
    union all
    select 'cost_per_discharge', 'statewide', 'Statewide',
        discharge_year, cast(sum(total_costs) as {{ double_type() }}), count(*)
    from discharges group by discharge_year
    union all
    select 'post_acute_rate', 'statewide', 'Statewide',
        discharge_year, cast(sum(case when post_acute then 1 else 0 end) as {{ double_type() }}), count(*)
    from discharges group by discharge_year
    union all
    select 'high_severity_share', 'statewide', 'Statewide',
        discharge_year, cast(sum(case when high_severity then 1 else 0 end) as {{ double_type() }}), count(*)
    from discharges group by discharge_year
    union all
    select 'ed_origin_rate', 'statewide', 'Statewide',
        discharge_year, cast(sum(case when ed_origin then 1 else 0 end) as {{ double_type() }}), count(*)
    from discharges group by discharge_year

),

by_service_line as (

    select 'alos_mdc' as metric,
        {{ dbt.concat(["'mdc:'", "mdc_code"]) }} as series_id,
        mdc_description as series_label,
        discharge_year,
        cast(sum(coalesce(los_days, 0)) as {{ double_type() }}) as numerator,
        count(*) as denominator
    from discharges
    where mdc_code is not null and trim(mdc_code) <> ''
    group by discharge_year, mdc_code, mdc_description
    union all
    select 'cost_per_discharge_mdc',
        {{ dbt.concat(["'mdc:'", "mdc_code"]) }},
        mdc_description,
        discharge_year,
        cast(sum(total_costs) as {{ double_type() }}),
        count(*)
    from discharges
    where mdc_code is not null and trim(mdc_code) <> ''
    group by discharge_year, mdc_code, mdc_description

),

unioned as (

    select * from statewide
    union all
    select * from by_service_line

)

select
    metric,
    series_id,
    series_label,
    discharge_year,
    numerator,
    denominator,
    numerator / nullif(denominator, 0) as value
from unioned
