{#-
  Cross-database helpers for the two targets (DuckDB dev, BigQuery cloud).
  Each macro dispatches on adapter type; default__ is the DuckDB spelling.
-#}

{% macro double_type() %}
  {{- return(adapter.dispatch('double_type', 'sparcs_dbt')()) -}}
{% endmacro %}
{% macro default__double_type() %}double{% endmacro %}
{% macro bigquery__double_type() %}float64{% endmacro %}


{#- Cast text to integer; unparseable values become NULL instead of erroring. -#}
{% macro try_cast_integer(expr) %}
  {{- return(adapter.dispatch('try_cast_integer', 'sparcs_dbt')(expr)) -}}
{% endmacro %}
{% macro default__try_cast_integer(expr) %}try_cast({{ expr }} as integer){% endmacro %}
{% macro bigquery__try_cast_integer(expr) %}safe_cast({{ expr }} as int64){% endmacro %}


{#- Exact (interpolated) median as a window function. Matches pandas .median(). -#}
{% macro median_over(expr, partition_by) %}
  {{- return(adapter.dispatch('median_over', 'sparcs_dbt')(expr, partition_by)) -}}
{% endmacro %}
{% macro default__median_over(expr, partition_by) -%}
  quantile_cont({{ expr }}, 0.5) over (partition by {{ partition_by }})
{%- endmacro %}
{% macro bigquery__median_over(expr, partition_by) -%}
  percentile_cont({{ expr }}, 0.5) over (partition by {{ partition_by }})
{%- endmacro %}


{#- January 1 of an integer year, as a DATE. -#}
{% macro year_start(year_expr) %}
  {{- return(adapter.dispatch('year_start', 'sparcs_dbt')(year_expr)) -}}
{% endmacro %}
{% macro default__year_start(year_expr) %}make_date({{ year_expr }}, 1, 1){% endmacro %}
{% macro bigquery__year_start(year_expr) %}date({{ year_expr }}, 1, 1){% endmacro %}
