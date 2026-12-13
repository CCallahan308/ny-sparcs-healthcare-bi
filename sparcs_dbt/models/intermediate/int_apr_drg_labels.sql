-- Canonical APR-DRG label per code (for example APR-DRG 720 reads
-- "SEPTICEMIA & ..." through 2020 and "SEPTICEMIA AND ..." from 2021).
-- Same most-recent-wording rule as int_service_line_labels.
-- Grain: one row per apr_drg_code.

with labels as (

    select
        apr_drg_code,
        apr_drg_description,
        row_number() over (
            partition by apr_drg_code
            order by discharge_year desc, apr_drg_description desc
        ) as label_rank
    from {{ ref('stg_discharges') }}
    where apr_drg_code is not null
      and apr_drg_description is not null

)

select apr_drg_code, apr_drg_description
from labels
where label_rank = 1
