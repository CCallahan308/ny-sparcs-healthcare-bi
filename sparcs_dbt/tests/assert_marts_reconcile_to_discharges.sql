-- Every additive mart must reconcile to the discharge-level model per year:
-- same discharge count and same estimated cost (within $1 for float sums).
-- Returns one row per (mart, year) that does not reconcile.

with base as (
    select discharge_year, count(*) as discharges, coalesce(sum(total_costs), 0) as cost
    from {{ ref('int_discharges_enriched') }}
    group by discharge_year
),

marts as (
    select 'mart_executive_kpis' as mart, discharge_year,
        sum(discharges) as discharges, coalesce(sum(estimated_cost), 0) as cost
    from {{ ref('mart_executive_kpis') }} group by discharge_year
    union all
    select 'mart_executive_trends', discharge_year,
        sum(discharges), coalesce(sum(estimated_cost), 0)
    from {{ ref('mart_executive_trends') }} group by discharge_year
    union all
    select 'mart_payer_exposure', discharge_year,
        sum(discharges), coalesce(sum(estimated_cost), 0)
    from {{ ref('mart_payer_exposure') }} group by discharge_year
    union all
    select 'mart_service_line_summary', discharge_year,
        sum(discharges), coalesce(sum(estimated_cost), 0)
    from {{ ref('mart_service_line_summary') }} group by discharge_year
)

select m.mart, m.discharge_year, m.discharges, b.discharges as expected_discharges,
    m.cost, b.cost as expected_cost
from marts as m
left join base as b on m.discharge_year = b.discharge_year
where b.discharge_year is null
   or m.discharges <> b.discharges
   or abs(m.cost - b.cost) > 1
