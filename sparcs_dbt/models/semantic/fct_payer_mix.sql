-- Statewide payer mix. Grain: discharge_year x payer_class.
-- Carries the year total on every row so share-of-total is a plain ratio.

with by_payer as (

    select discharge_year, payer_class, sum(discharges) as payer_discharges
    from {{ ref('mart_payer_exposure') }}
    group by discharge_year, payer_class

)

select
    {{ dbt.concat(["cast(discharge_year as " ~ dbt.type_string() ~ ")", "'|'", "payer_class"]) }}
        as payer_year_id,
    {{ year_start('discharge_year') }} as discharge_period_start,
    discharge_year,
    payer_class,
    payer_discharges,
    sum(payer_discharges) over (partition by discharge_year) as year_discharges,
    cast(payer_discharges as {{ double_type() }})
        / nullif(sum(payer_discharges) over (partition by discharge_year), 0)
        as payer_discharge_share
from by_payer
