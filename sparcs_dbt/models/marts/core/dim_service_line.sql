-- Service line (APR-MDC) dimension. Grain: one row per mdc_code.
select mdc_code, mdc_description
from {{ ref('int_service_line_labels') }}
