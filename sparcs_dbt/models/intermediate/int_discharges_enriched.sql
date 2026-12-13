-- Discharges with business mappings joined on.
-- Grain: one row per source discharge record (row count equals
-- stg_discharges; every join below is to a table unique on its key).
--   payer_class   : seed payer_class_map harmonizes the 2009-2016 "Source of
--                   Payment" and 2017+ "Payment Typology" taxonomies. Blank
--                   is 'Unknown'; any unmapped value is 'Other', never dropped.
--   post_acute    : seed post_acute_dispositions (SNF, rehab, LTC, hospice,
--                   custodial).
--   descriptions  : canonical latest-year labels per code.

with discharges as (

    select * from {{ ref('stg_discharges') }}

),

payer_map as (

    select payer_raw, payer_class from {{ ref('payer_class_map') }}

),

post_acute_map as (

    select disposition from {{ ref('post_acute_dispositions') }}

),

service_lines as (

    select mdc_code, mdc_description from {{ ref('int_service_line_labels') }}

),

drgs as (

    select apr_drg_code, apr_drg_description from {{ ref('int_apr_drg_labels') }}

)

select
    d.source_year,
    d.source_file,
    d.discharge_year,
    d.facility_id,
    d.facility_name,
    d.county,
    (trim(coalesce(d.facility_id, '')) = '') as facility_redacted,
    d.mdc_code,
    coalesce(sl.mdc_description, d.mdc_description) as mdc_description,
    d.apr_drg_code,
    coalesce(g.apr_drg_description, d.apr_drg_description) as apr_drg_description,
    d.severity_code,
    (d.severity_code >= 3) as high_severity,
    d.los_days,
    d.los_capped,
    d.ed_origin,
    d.admission_type,
    d.disposition_raw,
    (pa.disposition is not null) as post_acute,
    d.payer_raw,
    case
        when coalesce(d.payer_raw, '') = '' then 'Unknown'
        else coalesce(pm.payer_class, 'Other')
    end as payer_class,
    d.total_charges,
    d.total_costs,
    case
        when d.ccsr_diagnosis_code is not null then 'CCSR'
        when d.ccs_diagnosis_code is not null then 'CCS'
        else 'NONE'
    end as clinical_grouping
from discharges as d
left join payer_map as pm
    on d.payer_raw = pm.payer_raw
left join post_acute_map as pa
    on d.disposition_raw = pa.disposition
left join service_lines as sl
    on d.mdc_code = sl.mdc_code
left join drgs as g
    on d.apr_drg_code = g.apr_drg_code
