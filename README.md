# NY SPARCS Healthcare Operations BI

**Where do cost and throughput concentrate across New York hospitals, and which
facilities stand out once case mix is accounted for?**

An end-to-end healthcare analytics product built on New York State's public
SPARCS inpatient discharge data (2009-2024, about 2.2 million discharges a
year): a Python ingest that survives 16 years of schema drift, a tested dbt
transformation layer that runs on DuckDB locally and BigQuery in the cloud, a
governed metric layer, and a six-page Streamlit app for a hospital finance and
operations committee.

![Python 3.11 | 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-0F6E63)
![dbt-core 1.12](https://img.shields.io/badge/dbt--core-1.12-0F6E63)
![DuckDB](https://img.shields.io/badge/DuckDB-1.5-0F6E63)
![BigQuery target](https://img.shields.io/badge/BigQuery-target-0F6E63)
![Streamlit](https://img.shields.io/badge/Streamlit-1.63-0F6E63)
![License: MIT](https://img.shields.io/badge/license-MIT-0F6E63)

![The Executive Summary page of the Streamlit app](docs/screenshots/hero.png)

<table>
  <tr>
    <td width="33%"><a href="#the-app"><img src="docs/screenshots/home.png" alt="App home page"></a></td>
    <td width="33%"><a href="#architecture"><img src="docs/images/architecture.png" alt="Architecture diagram"></a></td>
    <td width="33%"><a href="#dbt-project"><img src="docs/images/dbt_lineage.png" alt="dbt lineage graph"></a></td>
  </tr>
  <tr>
    <td align="center"><b><a href="#the-app">The app</a></b><br>Home plus six decision pages</td>
    <td align="center"><b><a href="#architecture">Architecture</a></b><br>Public files to a tested product</td>
    <td align="center"><b><a href="#dbt-project">dbt lineage</a></b><br>Raw discharges to governed KPIs</td>
  </tr>
</table>

## At a glance

| | |
|---|---|
| **Data** | 16 annual public-use files, 37.6M discharge records, CCS and CCSR coding eras |
| **Transformation** | dbt project: 1 source, 3 seeds, staging, intermediate, 9 marts, 4 dimensions, 3 semantic models |
| **Quality gates** | 75 dbt data tests, 100 pytest tests, ruff lint and format, all in CI on every push |
| **Metrics** | 8 governed KPIs in dbt Semantic Layer YAML, each with an owner and a business question |
| **Analytics** | Case-mix adjusted facility cost index; XmR statistical process control |
| **Portability** | One dbt project, two warehouses: DuckDB (`dev`) and BigQuery (`bq`) |
| **Parity** | dbt marts match the legacy SQL marts exactly: 8 of 8 on 300,000 synthetic rows |

## What this project demonstrates

- **Analytics engineering.** A layered dbt project (sources, staging,
  intermediate, marts) with `ref()`/`source()` lineage, seeds for business
  mappings, generic, `dbt_utils` and singular tests, and a lineage graph drawn
  from the dbt manifest.
- **Metric governance.** KPIs are defined once in the dbt Semantic Layer,
  validated with MetricFlow, and documented with the decision each one
  supports. The write-up below explains which KPIs were left out and why.
- **Cross-warehouse SQL.** Dispatching macros handle the DuckDB and BigQuery
  differences (safe casts, window medians, reserved words, float partition
  keys) so one codebase builds on both.
- **Safe migration.** The legacy SQL stays as a parity oracle. A pytest suite
  compares row counts, columns and totals mart by mart, so the migration can
  be proven, not just asserted.
- **Healthcare domain judgment.** Estimated cost is never read as revenue,
  charges are never read as payment, small cells are suppressed, redacted
  records are kept out of facility comparisons, and control-chart signals are
  framed as prompts for investigation, not findings.
- **Product polish.** A consistent design system (Inter type, a palette
  checked for color-vision deficiency, KPI and chart cards) and honest charts:
  dotted lines bridge years that are missing from the data.

## The app

| Page | Business question |
|---|---|
| Executive Summary | Where do volume, cost, and throughput stand for the selected scope, and how do they compare with the prior year? |
| Service Lines | Which service lines and APR-DRGs concentrate estimated cost, and which are moving? |
| Payer Exposure | How are discharges and estimated cost distributed across payer classes, and how concentrated is that exposure? |
| Facility Benchmarks | Which facilities differ from patterns in the selected data after adjusting for case mix, and by how much? |
| Process Control | Which annual metrics show signals for investigation rather than routine variation? |
| Data Quality | What is in the data, what is missing, and what should not be compared across years? |

<table>
  <tr>
    <td width="33%" valign="top"><b>Executive Summary</b><br><img src="docs/screenshots/executive_summary.png" alt="Executive Summary page"></td>
    <td width="33%" valign="top"><b>Service Lines</b><br><img src="docs/screenshots/service_lines.png" alt="Service Lines page"></td>
    <td width="33%" valign="top"><b>Payer Exposure</b><br><img src="docs/screenshots/payer_exposure.png" alt="Payer Exposure page"></td>
  </tr>
  <tr>
    <td valign="top"><b>Facility Benchmarks</b><br><img src="docs/screenshots/facility_benchmarks.png" alt="Facility Benchmarks page"></td>
    <td valign="top"><b>Process Control</b><br><img src="docs/screenshots/process_control.png" alt="Process Control page"></td>
    <td valign="top"><b>Data Quality</b><br><img src="docs/screenshots/data_quality.png" alt="Data Quality page"></td>
  </tr>
</table>

Click any screenshot for the full page.

Screenshots show the hosted demo build: the committed demo marts, built from
50,000-record samples of 2009, 2011 and 2024. With only three sample years,
control limits are not computed and trend lines bridge the missing years.
A full 2009-2024 build fills every year.

### Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/Home.py                           # runs on the committed demo marts
```

Full instructions are in [Running locally](#running-locally).

## Business problem

New York hospital systems operate on thin margins driven by payer mix, case
complexity, and length of stay. A regional system's finance and operations
committee needs one view of where cost and throughput concentrate by facility,
service line, and payer, and which facilities show potential operational
outlier signals after accounting for case complexity. This project is that
view, built as version-controlled analytics the system owns end to end
instead of a per-seat BI tool dependency.

## Data source

[Hospital Inpatient Discharges (SPARCS De-Identified)](https://health.data.ny.gov/stories/s/SPARCS-PUF-Story-Page/wvua-rr23/)
public use files published by the New York State Department of Health, annual
releases 2009 through 2024 (~2.2M discharges per year). De-identified public
data only; nothing here attempts re-identification.

Facts that shape every interpretation, enforced in code and captions:

- Time grain is annual; the source strips discharge day and month.
- Estimated costs are DOH-derived estimates; charges are not reimbursement.
- No payment or revenue amounts exist in the source, so payer analysis is
  exposure analysis, not margin analysis.
- APR-DRG is the stable clinical key across years; CCS (pre-2018) and CCSR
  (2018+) categories are never compared across that boundary.
- Abortion-related discharges have facility fields redacted at source; they
  count in dataset totals and never in facility comparisons.

See [docs/limitations.md](docs/limitations.md) before quoting any figure.

## Architecture

![Architecture: SPARCS files are downloaded and ingested to DuckDB by Python, transformed and tested by dbt (with a BigQuery target), exported to Parquet marts, and served by the Streamlit app](docs/images/architecture.png)

Solid arrows are the local build: Python downloads and ingests the files to
DuckDB, `dbt build --target dev` builds and tests every model, a failed test
stops the run, and `src/transform.py` exports the marts to Parquet for the
app. Dashed arrows are the BigQuery target and the committed demo marts that
the public Streamlit Cloud build serves. The diagram is rendered by
`scripts/render_readme_diagrams.py`.

| Path | Responsibility |
|---|---|
| `src/` | Download, ingest, transform, metrics, quality, control charts |
| `sparcs_dbt/` | dbt project: sources, staging, intermediate and mart models, tests, governed metrics |
| `sql/` | Legacy staging and mart SQL, kept only as the parity oracle for `tests/test_dbt_parity.py` |
| `data/` | `raw/` and `processed/` gitignored; `marts/` is the local build output |
| `demo_marts/` | Committed sample-built marts; served when `data/marts/` is absent |
| `app/` | Streamlit pages and shared components (theme, filters, charts) |
| `scripts/` | Pipeline runner, mart validation, demo-mart export, screenshots and README diagrams |
| `tests/` | pytest suite; synthetic fixtures only, never SPARCS extracts |
| `docs/` | Architecture, data dictionary, metric definitions, limitations, SPC methodology |

## dbt project

![dbt lineage graph: sources and seeds, staging, intermediate, marts and dimensions, semantic models, governed KPIs](docs/images/dbt_lineage.png)

The SQL lives in `sparcs_dbt/` (dbt-core 1.12.8, dbt-duckdb 1.11.1,
dbt-bigquery 1.12.5, dbt_utils 1.4.2). The lineage above is drawn from
`sparcs_dbt/target/manifest.json` by `scripts/render_readme_diagrams.py`, so
it always matches the project: raw source and seeds, staging, intermediate,
marts and dimensions, semantic models, then the governed KPIs. For the
interactive graph with column docs, run `dbt docs generate && dbt docs serve`.

| Layer | Models | Rule |
|---|---|---|
| Source | `sparcs.raw_discharges` (table `stg_discharges` written by `src/ingest.py`) | Loaded by Python; header aliasing across schema eras stays there |
| Staging | `stg_discharges` | Renames, trims and casts only; no rows dropped |
| Intermediate | `int_discharges_enriched`, `int_service_line_labels`, `int_apr_drg_labels` | Joins to seeds (payer map, post-acute dispositions) and canonical labels |
| Marts | 8 `mart_*` models + `mart_facility_cost_index`; `dim_*` dimensions | The 8 marts match the app's Parquet files one for one |
| Semantic | `fct_executive_kpis`, `fct_payer_mix`, `fct_facility_cost_index`, `time_spine_daily` | Semantic models and metrics (latest YAML spec) |

Tests: not_null and unique on keys, grain tests
(`dbt_utils.unique_combination_of_columns`), accepted values for payer class,
service line (APR-MDC) codes and severity, relationships from every mart to
its dimensions, `dbt_utils.expression_is_true` for cost index > 0, and
singular tests that reconcile every additive mart to the discharge-level
model and check that payer shares sum to 1. One test is a warning on
purpose: `assert_cost_per_day_numerator_matches_denominator` (see Metrics).

XmR control limits stay in Python (`src/control_charts.py`). dbt builds the
numerator / denominator series they read; the limit and run rules are
stateful series logic that reads better and tests better in Python.

### Running dbt

```bash
cd sparcs_dbt
cp profiles.example.yml profiles.yml      # gitignored; no secrets in it
dbt deps
dbt build --target dev                    # DuckDB: ../data/processed/sparcs.duckdb
dbt docs generate && dbt docs serve       # lineage and column docs
```

`python scripts/run_pipeline.py` does the whole local run: Python ingest,
`dbt build --target dev`, then Parquet export for the app. A failed dbt test
stops the run before any Parquet is written. `SPARCS_DUCKDB_PATH` overrides
the DuckDB file dbt uses.

Parity with the legacy SQL: `pytest tests/test_dbt_parity.py` builds both
paths from the fixtures and compares row counts, column lists and totals per
mart, plus the dbt cost index against `src/metrics.py`. After rebuilding the
50k samples, `SPARCS_COMPARE_DEMO_MARTS=1 pytest tests/test_dbt_parity.py`
also compares the new marts with the committed `demo_marts/`.

### BigQuery target

The `bq` target uses your own Google login (`method: oauth`), so no key
file exists anywhere.

```bash
gcloud auth application-default login
export SPARCS_BQ_PROJECT=<your-sandbox-project-id>
bq --location=US mk --dataset "$SPARCS_BQ_PROJECT:sparcs_raw"
bq --location=US mk --dataset "$SPARCS_BQ_PROJECT:sparcs_analytics"
python scripts/export_raw_for_bigquery.py          # 50k-sample raw table to Parquet
bq load --source_format=PARQUET --replace \
    "$SPARCS_BQ_PROJECT:sparcs_raw.stg_discharges" "data/bigquery_export/*.parquet"
cd sparcs_dbt && dbt build --target bq
```

Sandbox limits (no billing account): 10 GiB lifetime storage, 1 TiB of
queries a month, and tables expire after 60 days, so rerun the load before a
demo. DML is not available in the sandbox; this project only uses
`CREATE TABLE AS` and `SELECT`, so it does not need it. The profile also caps
any one query at 10 GB billed.

DuckDB and BigQuery differ in a few places; macros in
`sparcs_dbt/macros/cross_db.sql` and dbt's cross-database macros cover them:

| Need | DuckDB | BigQuery |
|---|---|---|
| Safe integer cast | `try_cast(x as integer)` | `safe_cast(x as int64)` |
| Exact median (window) | `quantile_cont(x, 0.5) over (...)` | `percentile_cont(x, 0.5) over (...)` |
| Double type | `double` | `float64` |
| Year to date | `make_date(y, 1, 1)` | `date(y, 1, 1)` |
| Latest label per code | `arg_max(label, (year, label))` | replaced by `row_number()` on both |
| Filtered aggregates | `count(*) filter (where ...)` | replaced by `sum(case ...)` on both |
| Column named `rows` | allowed | reserved word, quoted with `adapter.quote` |
| Tie-aware percentile | `partition by` a float | floats cannot be partition keys; two `rank()` calls instead |

## Metrics

Every KPI has one written definition, one implementation, and tests on hand
calculated values. Full detail in
[docs/metric_definitions.md](docs/metric_definitions.md).

| Metric | Definition |
|---|---|
| Discharges | Count of discharge records after staging inclusion rules |
| Cost per discharge | Sum of estimated costs / discharges |
| Cost per day | Sum of estimated costs / sum of LOS; zero or missing LOS excluded, never divide by zero |
| ALOS | Mean length of stay at the selected grain |
| High-severity share | Discharges with APR severity of illness 3 or 4 / all discharges |
| ED-origin rate | Admissions originating in an emergency department / all admissions |
| Post-acute discharge rate | Discharges to SNF, rehab, or other documented non-home destinations / all discharges |
| Payer exposure | Share of discharges and of estimated cost by payer class; labeled exposure, never revenue or margin |
| Facility cost index | Case-mix adjusted index, below |

### Governed metric layer (dbt)

`sparcs_dbt/models/semantic/_semantic.yml` defines 8 KPIs with the dbt 1.12
Semantic Layer YAML spec. Each has a description, an owner and the business
question it answers (`config.meta`). Check them with MetricFlow
(`pip install dbt-metricflow`, then `mf validate-configs`).

| # | Metric | Type | Business question |
|---|---|---|---|
| 1 | `discharges` | simple | How many inpatient stays, and is volume growing? |
| 2 | `cost_per_discharge` | ratio | What does an average stay cost to deliver? |
| 3 | `cost_per_day` | ratio | Is cost growth daily intensity rather than longer stays? |
| 4 | `alos` | ratio | Are patients staying longer or shorter? |
| 5 | `high_severity_share` | ratio | Is the case mix getting sicker? |
| 6 | `ed_origin_rate` | ratio | How dependent is volume on the ED? |
| 7 | `payer_mix_share` | ratio | How exposed is volume to each payer class? |
| 8 | `cost_index` | ratio | Which facilities cost more than peers for the same case mix? |

Metrics 1 to 6 are every card on the Executive Summary page. Input metrics
(estimated cost, LOS days and the counts behind each rate) are defined too,
but they are building blocks, not KPIs.

**Why these 8 metrics.** A KPI earns a place when a page shows it and a
decision turns on it. Left out on purpose:

- *Average charges.* Charges are chargemaster list prices, not cost or
  payment, and the app never shows them; a governed "average charges" KPI
  would invite exactly the misreading `docs/limitations.md` warns against.
- *Post-acute discharge rate.* Built in the marts and charted on Process
  Control, but no headline card uses it; it can be promoted later.
- *Payer share of estimated cost.* Same story as payer discharge share in a
  second unit; one exposure KPI is enough at the top.
- *Total estimated cost.* An input to the cost ratios; on its own it mostly
  tracks volume.
- *Percentile ranks and suppression counts.* Benchmark diagnostics, not KPIs.

Known definition gap: metric 3 says missing LOS leaves the denominator, but
the cost of those rows stays in the numerator (legacy behavior, kept for
parity). The warning test above reports the affected rows each build.

**Facility cost index** (indirect standardization): per facility and APR-DRG,
cost per discharge = estimated cost / discharges; the benchmark for
a DRG is the median of facility-level cost per discharge among qualifying
facilities; expected benchmark cost = sum over qualifying DRGs of discharges x
that DRG's median; index = total estimated cost / expected benchmark cost.
The facility's own discharge mix self-weights the rollup, so no arbitrary
weighting is introduced. Comparisons below 30 facility-DRG discharges in the
period are suppressed and counted, not silently dropped; facilities below 100
total discharges get no index and a low-volume caution. An index above 1.0 is
a signal for investigation, not a finding of inefficiency.

**Process control** uses XmR charts on annual series: centerline = mean of
baseline years (2020 excluded by default as an assignable-cause period, still
displayed and shaded), sigma = mean moving range / 1.128, limits at
centerline ± 3 sigma. Limits are the voice of the process, never targets.
Two rules: a point beyond a 3-sigma limit, and a run of 8 consecutive points
on one side of the centerline. Flags read as potential special-cause
variation, a signal for investigation. Method detail in
[docs/spc_methodology.md](docs/spc_methodology.md).

## Running locally

Requires Python 3.11 or 3.12.

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
```

The app runs immediately on the committed demo marts:

```bash
streamlit run app/Home.py
```

To build real marts, download data first. Samples (~20 MB each) exercise the
full pipeline including schema drift:

```bash
python -m src.download --sample 50000 --years 2009 2011 2024
```

Full extracts (~10 GB total) build production marts:

```bash
python -m src.download --years 2009 2010 2011 2012 2013 2014 2015 2016 \
                          2017 2018 2019 2020 2021 2022 2023 2024
python scripts/run_pipeline.py
python scripts/validate_marts.py
```

Locally built marts always take precedence over the demo marts. Optional:
keep large raw files outside the repository by pointing `SPARCS_BI_DATA_ROOT`
at another directory; marts always stay inside the repository.

## Deployment (Streamlit Community Cloud)

The repository is deploy-ready as is: the app falls back to `demo_marts/` when
no local build exists, requirements are pinned, and no secrets are needed.

1. Push this repository to GitHub.
1. At [share.streamlit.io](https://share.streamlit.io), connect the GitHub
   account, and create an app from this repository.
1. Main file path: `app/Home.py`. Select Python **3.11** in Advanced settings,
   matching the CI environment. The project supports Python 3.11 and 3.12.
1. No secrets or custom build commands are required.

The Arrow pin matches the 24.0.0 version installed by Community Cloud's
bootstrap, which replaced the previously requested 25.0.1 during deployment.

The default hosted demo serves the committed marts (under 0.5 MB), built
from **50,000 public records each for 2009, 2011, and 2024**. Every page
discloses sample fallback and labels sample-wide comparisons accordingly.
Sample aggregates are not statewide totals or hospital performance findings.
Three sample years cannot support the six-point control-chart baseline;
the app shows the available series and explains the missing limits.

Locally built `data/marts/` files take precedence one mart at a time.
Local file presence does not establish full statewide coverage: local marts
can also come from sample downloads. Local views use neutral dataset labels.
Data Quality reads run metadata beside its displayed mart and reports when
that associated metadata is missing; it does not borrow another build's metadata.
`SPARCS_BI_DATA_ROOT` changes raw and working-data paths, not the mart path.
Hosting full extracts and marts requires separate resource sizing; this
sample deployment does not require those downloads.

## Design decisions

| Decision | Why |
|---|---|
| Keep ingest in Python, transform in dbt | Header aliasing across 16 years of schema drift is procedural; everything after the raw table is set-based SQL with tests |
| DuckDB locally, Parquet marts for the app | Zero-infrastructure dev loop; the app reads small columnar files and never touches the warehouse |
| BigQuery as a second dbt target | Shows the same models run in a cloud warehouse; sandbox-friendly (no DML, query cap in the profile) |
| XmR limits in Python, not SQL | dbt builds the series; stateful run rules read and test better in Python |
| Legacy SQL kept as a test oracle | Proves the migration mart by mart; delete it once parity has held on full data |
| Demo marts committed | The hosted app works with no downloads or secrets; every page labels sample data |

## Roadmap

- Retire `sql/` after parity holds on a full 2009-2024 build.
- Serve KPIs to the app through the dbt Semantic Layer instead of mart columns.
- Incremental models per discharge year, so a new annual release rebuilds one partition.
- Add source freshness and row-count anomaly checks on new annual releases.

## Testing and CI

```bash
ruff check .
ruff format --check .
pytest -q
```

CI runs the same gates on every push and pull request.
`.github/workflows/ci.yml` also runs `dbt build --target dev` on the
fixture sample (`scripts/load_fixture_sample.py`); BigQuery stays out of CI,
so CI needs no Google credentials. Tests cover ingest
header normalization across the real schema variants, mart reconciliation,
hand-calculated KPI and cost-index values, control-chart rules with fixtures
whose limits are computed by hand, page rendering, KPI-to-mart
reconciliation, and empty-state behavior. Synthetic fixtures only: no SPARCS
extract is ever committed or fetched by a test.

## Documentation

| Document | Contents |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Layer design, mart grains, milestone status |
| [docs/data_dictionary.md](docs/data_dictionary.md) | Source registry and verified value domains |
| [docs/metric_definitions.md](docs/metric_definitions.md) | Precise KPI definitions and units |
| [docs/spc_methodology.md](docs/spc_methodology.md) | XmR construction, rules, exclusion policy |
| [docs/schema_drift.md](docs/schema_drift.md) | Year-by-year schema changes and handling |
| [docs/limitations.md](docs/limitations.md) | Known limitations and interpretation caveats |

## License

[MIT](LICENSE)
