-- APR-DRG dimension. Grain: one row per apr_drg_code.
select apr_drg_code, apr_drg_description
from {{ ref('int_apr_drg_labels') }}
