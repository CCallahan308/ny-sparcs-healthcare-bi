-- Data quality summary. Exported as data_quality_summary.parquet.
-- Grain: discharge_year. Completeness rates are fractions of rows with a
-- usable value per core field; invalid-value counts flag negatives.
-- source_file and clinical_grouping use max() (one value per year in
-- practice) so the pick is deterministic; the legacy SQL used any_value().

select
    discharge_year as year,
    max(source_file) as source_file,
    -- ROWS is reserved in BigQuery, so the column name is quoted per adapter.
    count(*) as {{ adapter.quote('rows') }},
    count(distinct case when not facility_redacted then facility_id end) as distinct_facilities,
    count(distinct apr_drg_code) as distinct_apr_drgs,
    avg(case when facility_redacted then 1 else 0 end) as facility_redacted_share,
    avg(case when trim(coalesce(apr_drg_code, '')) = '' then 1 else 0 end) as apr_drg_missing_share,
    avg(case when severity_code is null then 1 else 0 end) as severity_missing_share,
    avg(case when los_days is null then 1 else 0 end) as los_missing_share,
    avg(case when ed_origin is null then 1 else 0 end) as ed_indicator_missing_share,
    avg(case when payer_class = 'Unknown' then 1 else 0 end) as payer_unknown_share,
    avg(case when trim(coalesce(disposition_raw, '')) = '' then 1 else 0 end)
        as disposition_missing_share,
    avg(case when total_charges is null then 1 else 0 end) as charges_missing_share,
    avg(case when total_costs is null then 1 else 0 end) as costs_missing_share,
    sum(case when total_charges < 0 then 1 else 0 end) as negative_charges,
    sum(case when total_costs < 0 then 1 else 0 end) as negative_costs,
    sum(case when los_days < 0 then 1 else 0 end) as negative_los,
    sum(case when los_capped then 1 else 0 end) as los_capped,
    max(clinical_grouping) as clinical_grouping
from {{ ref('int_discharges_enriched') }}
group by discharge_year
