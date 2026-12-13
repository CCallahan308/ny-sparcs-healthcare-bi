-- Facility dimension. Grain: one row per non-redacted facility_id.
-- Name and county come from the facility's most recent year.
with ranked as (

    select
        facility_id,
        facility_name,
        county,
        row_number() over (
            partition by facility_id
            order by discharge_year desc, facility_name desc, county desc
        ) as name_rank
    from {{ ref('int_discharges_enriched') }}
    where not facility_redacted

)

select facility_id, facility_name, county
from ranked
where name_rank = 1
