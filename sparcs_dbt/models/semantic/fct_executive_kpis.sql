-- Semantic view over mart_executive_kpis: adds a row key and a DATE for the
-- discharge year so MetricFlow can aggregate over time. The source is annual
-- only (day and month are stripped), so the period start is January 1.

select
    {{ dbt_utils.generate_surrogate_key([
        'discharge_year', 'facility_id', 'facility_name', 'county',
        'facility_redacted', 'mdc_code', 'mdc_description', 'payer_class'
    ]) }} as kpi_row_id,
    {{ year_start('discharge_year') }} as discharge_period_start,
    discharge_year,
    facility_id,
    county,
    facility_redacted,
    mdc_code,
    mdc_description as service_line,
    payer_class,
    discharges,
    estimated_cost,
    los_days_sum,
    high_severity_discharges,
    ed_origin_discharges,
    post_acute_discharges
from {{ ref('mart_executive_kpis') }}
