-- Canonical APR-MDC label per code.
-- NY DOH rewords labels across years. Each code takes the wording of its
-- most recent year; ties inside a year go to the greatest wording, so the
-- pick is deterministic. Same rule as the legacy arg_max() SQL, written
-- with row_number() so it runs on DuckDB and BigQuery.
-- Grain: one row per mdc_code.

with labels as (

    select
        mdc_code,
        mdc_description,
        row_number() over (
            partition by mdc_code
            order by discharge_year desc, mdc_description desc
        ) as label_rank
    from {{ ref('stg_discharges') }}
    where mdc_code is not null
      and mdc_description is not null

)

select mdc_code, mdc_description
from labels
where label_rank = 1
