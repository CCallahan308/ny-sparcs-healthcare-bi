{{ config(severity='warn') }}
-- Metric 3 (docs/metric_definitions.md) excludes missing LOS from the
-- cost-per-day denominator. The legacy SQL, kept here for parity, still
-- counts those rows' cost in the numerator, which inflates cost per day.
-- This warns with the affected years until the definition is settled.

select
    discharge_year,
    count(*) as rows_with_cost_but_no_los,
    sum(total_costs) as cost_without_los_days
from {{ ref('int_discharges_enriched') }}
where los_days is null
  and total_costs is not null
group by discharge_year
