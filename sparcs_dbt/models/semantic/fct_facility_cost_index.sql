-- Semantic view over mart_facility_cost_index with a row key and period date.

select
    {{ dbt.concat(["cast(discharge_year as " ~ dbt.type_string() ~ ")", "'|'", "facility_id"]) }}
        as facility_year_id,
    {{ year_start('discharge_year') }} as discharge_period_start,
    discharge_year,
    facility_id,
    county,
    status,
    cost_index,
    indexed_estimated_cost,
    indexed_expected_cost
from {{ ref('mart_facility_cost_index') }}
