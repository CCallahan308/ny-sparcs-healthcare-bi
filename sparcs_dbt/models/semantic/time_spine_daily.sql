{{ config(materialized='table') }}
-- Daily time spine for MetricFlow, covering the SPARCS history (2009+).

with days as (

    {{ dbt.date_spine('day', year_start(2009), year_start(2031)) }}

)

select cast(date_day as date) as date_day
from days
