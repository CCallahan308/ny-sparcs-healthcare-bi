-- Staging: renames, trims and casts only. No business mappings.
-- Grain: one row per source discharge record (no rows dropped).

with source as (

    select * from {{ source('sparcs', 'raw_discharges') }}

)

select
    source_year,
    source_file,
    discharge_year,
    facility_id,
    facility_name,
    hospital_county as county,
    trim(apr_mdc_code) as mdc_code,
    trim(apr_mdc_description) as mdc_description,
    trim(apr_drg_code) as apr_drg_code,
    trim(apr_drg_description) as apr_drg_description,
    -- Numeric severity 0-4; NULL when word-form or blank.
    {{ try_cast_integer('apr_severity_of_illness') }} as severity_code,
    length_of_stay as los_days,
    los_capped,
    (emergency_department_indicator = 'Y') as ed_origin,
    trim(type_of_admission) as admission_type,
    trim(patient_disposition) as disposition_raw,
    trim(payment_typology_1) as payer_raw,
    total_charges,
    total_costs,
    ccsr_diagnosis_code,
    ccs_diagnosis_code
from source
