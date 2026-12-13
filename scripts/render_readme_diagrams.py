# ruff: noqa: E501  (inline HTML and CSS templates)
"""Render the README's architecture diagram and dbt lineage graph to PNG.

Development-only tool; not part of the pipeline or deployment. The lineage
graph is read from the dbt manifest, so it always matches the project:

    cd sparcs_dbt && dbt parse --profiles-dir . && cd ..
    python scripts/render_readme_diagrams.py

Requires Playwright and a local Chrome (channel="chrome"), like
scripts/capture_screenshots.py. Writes docs/images/architecture.png and
docs/images/dbt_lineage.png.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "sparcs_dbt" / "target" / "manifest.json"
OUT_DIR = ROOT / "docs" / "images"

# Shared look: the app's palette (app/components/theme.py) and Inter.
BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap');
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: Inter, 'Segoe UI', sans-serif; color: #1D2523; background: #FFFFFF; }
#canvas { position: relative; padding: 44px 48px 40px; background: #F7F8F8; }
h1 { font-size: 26px; font-weight: 700; letter-spacing: -0.01em; }
.sub { font-size: 15px; color: #5B6663; margin-top: 6px; }
.mono { font-family: 'JetBrains Mono', Consolas, monospace; font-size: 12.5px; }
svg.edges { position: absolute; inset: 0; pointer-events: none; overflow: visible; }
"""

# Draws a smooth curve from the right edge of each source box to the left
# edge of each target box. Edges are [from_id, to_id, dashed].
EDGE_JS = """
(edges) => {
  const canvas = document.getElementById('canvas');
  const box = canvas.getBoundingClientRect();
  const svg = document.querySelector('svg.edges');
  svg.setAttribute('width', box.width); svg.setAttribute('height', box.height);
  const ns = 'http://www.w3.org/2000/svg';
  const defs = document.createElementNS(ns, 'defs');
  defs.innerHTML = `<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5"
      markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="#8FA7A2"/></marker>`;
  svg.appendChild(defs);
  for (const [from, to, dashed] of edges) {
    const a = document.getElementById(from).getBoundingClientRect();
    const b = document.getElementById(to).getBoundingClientRect();
    const x1 = a.right - box.left, y1 = a.top + a.height / 2 - box.top;
    const x2 = b.left - box.left - 2, y2 = b.top + b.height / 2 - box.top;
    const p = document.createElementNS(ns, 'path');
    if (Math.abs(a.left - b.left) < 2) {
      // Same column: loop out to the right and come back into the target.
      const xr = b.right - box.left + 2, bulge = 34;
      p.setAttribute('d', `M${x1},${y1} C${x1 + bulge},${y1} ${xr + bulge},${y2} ${xr},${y2}`);
    } else {
      const dx = Math.max(30, (x2 - x1) * 0.5);
      p.setAttribute('d', `M${x1},${y1} C${x1 + dx},${y1} ${x2 - dx},${y2} ${x2},${y2}`);
    }
    p.setAttribute('fill', 'none');
    p.setAttribute('stroke', '#A9BDB8');
    p.setAttribute('stroke-width', '1.6');
    if (dashed) p.setAttribute('stroke-dasharray', '5 5');
    p.setAttribute('marker-end', 'url(#arrow)');
    svg.insertBefore(p, svg.firstChild.nextSibling);
  }
}
"""

# ---------------------------------------------------------------- lineage

LAYERS = [
    ("sources", "Sources and seeds", "#2E7D32", "#E8F3E9"),
    ("staging", "Staging", "#0F6E63", "#E3F1EE"),
    ("intermediate", "Intermediate", "#0F6E63", "#E3F1EE"),
    ("marts", "Marts and dimensions", "#0B4F47", "#D7EAE6"),
    ("semantic", "Semantic models", "#6A4C93", "#EEE8F6"),
    ("metrics", "Governed KPIs", "#B4475E", "#FBE9ED"),
]

# Row order inside each column, chosen to keep edges from crossing.
ORDER = {
    "sources": [
        "raw_discharges",
        "payer_class_map",
        "post_acute_dispositions",
        "payer_classes",
    ],
    "staging": ["stg_discharges"],
    "intermediate": ["int_apr_drg_labels", "int_service_line_labels", "int_discharges_enriched"],
    "marts": [
        "dim_apr_drg",
        "dim_service_line",
        "mart_executive_kpis",
        "mart_executive_trends",
        "mart_service_line_summary",
        "mart_payer_exposure",
        "mart_facility_benchmarks",
        "mart_facility_drg_benchmarks",
        "mart_facility_cost_index",
        "mart_process_control_series",
        "mart_data_quality_summary",
        "dim_facility",
        "dim_payer_class",
    ],
}


def load_lineage() -> tuple[dict[str, list[str]], list[tuple[str, str]], dict[str, str]]:
    """Return column membership, edges and display labels from the manifest."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    columns: dict[str, list[str]] = {key: [] for key, *_ in LAYERS}
    edges: list[tuple[str, str]] = []
    labels: dict[str, str] = {}

    for source in manifest["sources"].values():
        columns["sources"].append(source["name"])
        labels[source["name"]] = f"{source['source_name']}.{source['name']}"

    for node in manifest["nodes"].values():
        kind, name = node["resource_type"], node["name"]
        if kind == "seed":
            columns["sources"].append(name)
            labels[name] = f"{name} (seed)"
        elif kind == "model":
            if name == "time_spine_daily":
                continue  # MetricFlow plumbing, no lineage of its own
            folder = node["fqn"][1]
            column = "marts" if folder == "marts" else folder
            columns[column].append(name)
            labels[name] = name
            for parent in node["depends_on"]["nodes"]:
                edges.append((parent.split(".")[-1], name))

    # Semantic models sit on the fct_ models; a KPI is the top-level metric
    # (ratio metrics plus the discharge count), linked to the semantic
    # models its inputs come from.
    semantic_models = {sm["name"] for sm in manifest["semantic_models"].values()}
    metrics = {m["name"]: m for m in manifest["metrics"].values()}

    def models_behind(metric_name: str) -> set[str]:
        found: set[str] = set()
        for dep in metrics[metric_name]["depends_on"]["nodes"]:
            dep_name = dep.split(".")[-1]
            if dep_name in semantic_models:
                found.add(dep_name)
            elif dep_name in metrics:
                found |= models_behind(dep_name)
        return found

    kpis = [n for n, m in metrics.items() if m["type"] == "ratio"] + ["discharges"]
    for name in kpis:
        node_id = f"kpi_{name}"
        columns["metrics"].append(node_id)
        labels[node_id] = metrics[name]["label"]
        for model in sorted(models_behind(name)):
            edges.append((model, node_id))

    # fct_ models are the semantic layer's tables; keep them in that column.
    columns["semantic"] = [n for n in columns["semantic"] if n.startswith("fct_")]

    for column, order in ORDER.items():
        rank = {name: i for i, name in enumerate(order)}
        columns[column].sort(key=lambda n: rank.get(n, len(rank)))
    kpi_rank = {
        f"kpi_{n}": i
        for i, n in enumerate(
            [
                "discharges",
                "cost_per_discharge",
                "cost_per_day",
                "alos",
                "high_severity_share",
                "ed_origin_rate",
                "payer_mix_share",
                "cost_index",
            ]
        )
    }
    columns["metrics"].sort(key=lambda n: kpi_rank.get(n, 99))
    semantic_rank = {"fct_executive_kpis": 0, "fct_payer_mix": 1, "fct_facility_cost_index": 2}
    columns["semantic"].sort(key=lambda n: semantic_rank.get(n, 9))

    known = {n for names in columns.values() for n in names}
    edges = [(a, b) for a, b in dict.fromkeys(edges) if a in known and b in known]
    return columns, edges, labels


def lineage_html(columns, labels, test_count: int) -> str:
    cols = []
    for key, title, ink, fill in LAYERS:
        chips = "".join(
            f'<div class="node" id="{html.escape(n)}" style="border-color:{ink};background:{fill}">'
            f'<span class="{"" if key == "metrics" else "mono"}">{html.escape(labels[n])}</span></div>'
            for n in columns[key]
        )
        cols.append(
            f'<div class="col"><div class="head" style="color:{ink}">'
            f'<span class="dot" style="background:{ink}"></span>{title}'
            f'<span class="count">{len(columns[key])}</span></div>'
            f'<div class="stack">{chips}</div></div>'
        )
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>{BASE_CSS}
#canvas {{ width: 1960px; }}
.cols {{ display: grid; grid-template-columns: 240px 180px 230px 290px 230px 270px;
        column-gap: 72px; margin-top: 30px; position: relative; z-index: 1; }}
.head {{ font-size: 13px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
        display: flex; align-items: center; gap: 8px; height: 24px; }}
.dot {{ width: 8px; height: 8px; border-radius: 50%; }}
.count {{ margin-left: auto; font-size: 12px; color: #5B6663; background: #fff;
         border: 1px solid #DCE3E1; border-radius: 10px; padding: 1px 8px; letter-spacing: 0; }}
.col {{ display: flex; flex-direction: column; }}
.stack {{ display: flex; flex-direction: column; justify-content: center; gap: 11px;
         flex: 1; margin-top: 18px; }}
.node {{ border: 1.5px solid; border-radius: 8px; padding: 9px 12px; font-size: 14px;
        font-weight: 500; box-shadow: 0 1px 2px rgba(16,40,36,.06); }}
.foot {{ display: flex; gap: 28px; margin-top: 26px; font-size: 13.5px; color: #5B6663; }}
.foot b {{ color: #1D2523; }}
</style></head><body><div id="canvas"><svg class="edges"></svg>
<h1>dbt lineage: raw discharges to governed KPIs</h1>
<div class="sub">Generated from <span class="mono">sparcs_dbt/target/manifest.json</span>.
One project builds on DuckDB (<span class="mono">dev</span>) and BigQuery (<span class="mono">bq</span>).</div>
<div class="cols">{"".join(cols)}</div>
<div class="foot"><span><b>{test_count}</b> dbt data tests guard every layer</span>
<span><b>Singular tests</b> reconcile every additive mart to discharge level</span>
<span><b>KPIs</b> are dbt Semantic Layer metrics, validated with MetricFlow</span></div>
</div></body></html>"""


# ---------------------------------------------------------------- architecture

ARCH_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>%(css)s
#canvas { width: 1880px; }
.row { display: grid; grid-template-columns: 250px 290px 420px 290px 280px; column-gap: 62px;
       margin-top: 34px; position: relative; z-index: 1; align-items: start; }
.stage-title { font-size: 12.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
               color: #0F6E63; margin-bottom: 10px; }
.card { background: #fff; border: 1.5px solid #CFDDD9; border-radius: 12px; padding: 16px 18px;
        box-shadow: 0 2px 6px rgba(16,40,36,.06); }
.card + .card { margin-top: 16px; }
.card h3 { font-size: 16.5px; font-weight: 700; }
.card p { font-size: 13.5px; color: #4A5552; margin-top: 6px; line-height: 1.45; }
.card .mono { color: #0B4F47; }
.dbt { border-color: #0F6E63; border-width: 2px; }
.dbt .layers { display: flex; flex-direction: column; gap: 7px; margin-top: 12px; }
.dbt .layer { display: flex; justify-content: space-between; align-items: center; background: #E3F1EE;
              border-radius: 7px; padding: 7px 11px; font-size: 13.5px; font-weight: 600; color: #0B4F47; }
.dbt .layer span { font-weight: 400; color: #4A5552; font-size: 12.5px; }
.pill { display: inline-block; font-size: 12px; font-weight: 600; border-radius: 20px; padding: 3px 10px;
        margin: 10px 6px 0 0; background: #F1F4F3; color: #2B3533; border: 1px solid #DCE3E1; }
.pill.teal { background: #0F6E63; color: #fff; border-color: #0F6E63; }
.cloud { border-style: dashed; background: #FBFCFC; }
.app { background: linear-gradient(135deg, #0B4F47, #12897A); border: none; color: #fff; }
.app h3, .app p { color: #fff; }
.app p { opacity: .9; }
.app .pages { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 12px; }
.app .pages div { background: rgba(255,255,255,.14); border-radius: 6px; padding: 5px 8px; font-size: 12.5px; }
.gates { margin-top: 34px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px;
         position: relative; z-index: 1; }
.gate { background: #fff; border: 1px solid #DCE3E1; border-left: 4px solid #0F6E63; border-radius: 8px;
        padding: 11px 14px; font-size: 13.5px; color: #4A5552; }
.gate b { display: block; color: #1D2523; font-size: 15px; margin-bottom: 2px; }
.legend { display: flex; gap: 22px; font-size: 13px; color: #5B6663; margin-top: 18px; align-items: center; }
.legend i { display: inline-block; width: 30px; border-top: 2px solid #A9BDB8; margin-right: 7px; vertical-align: middle; }
.legend i.d { border-top-style: dashed; }
</style></head><body><div id="canvas"><svg class="edges"></svg>
<h1>Architecture</h1>
<div class="sub">Public SPARCS files to a tested, governed Streamlit product. Local runs use DuckDB end to end; the same dbt project also builds on BigQuery.</div>
<div class="row">
  <div><div class="stage-title">Source</div>
    <div class="card" id="src"><h3>health.data.ny.gov</h3>
      <p>16 annual SPARCS public-use files, 2009-2024, about 2.2M discharges a year.</p>
      <p>Registry: <span class="mono">src/sources.toml</span></p></div></div>
  <div><div class="stage-title">Ingest (Python)</div>
    <div class="card" id="dl"><h3>Download</h3><p><span class="mono">src/download.py</span>: retries and a download manifest; raw CSVs stay out of git.</p></div>
    <div class="card" id="ing"><h3>Ingest to DuckDB</h3><p><span class="mono">src/ingest.py</span>: header aliasing across 16 years of schema drift into one raw table.</p></div></div>
  <div><div class="stage-title">Transform (dbt)</div>
    <div class="card dbt" id="dbt"><h3>sparcs_dbt</h3>
      <div class="layers">
        <div class="layer">Staging <span>rename, trim, cast</span></div>
        <div class="layer">Intermediate <span>seeds, canonical labels</span></div>
        <div class="layer">Marts + dimensions <span>9 marts, 4 dims</span></div>
        <div class="layer">Semantic layer <span>8 governed KPIs</span></div>
      </div>
      <span class="pill teal">75 data tests</span><span class="pill">dbt_utils</span><span class="pill">MetricFlow</span></div>
    <div class="card cloud" id="bq"><h3>BigQuery target</h3><p><span class="mono">export_raw_for_bigquery.py</span> loads the raw table; <span class="mono">dbt build --target bq</span> builds the same models.</p></div></div>
  <div><div class="stage-title">Serve</div>
    <div class="card" id="pq"><h3>Parquet marts</h3><p><span class="mono">src/transform.py</span> exports 8 ZSTD marts; a failed dbt test stops the run first.</p></div>
    <div class="card" id="demo"><h3>Demo marts</h3><p>Committed 50k-row sample build, served when full marts are absent.</p></div></div>
  <div><div class="stage-title">Product</div>
    <div class="card app" id="app"><h3>Streamlit app</h3><p>Cached loaders read marts only.</p>
      <div class="pages"><div>Executive Summary</div><div>Service Lines</div><div>Payer Exposure</div>
      <div>Facility Benchmarks</div><div>Process Control</div><div>Data Quality</div></div></div>
    <div class="card cloud" id="cloud"><h3>Streamlit Community Cloud</h3><p>Public build on the demo marts.</p></div></div>
</div>
<div class="gates">
  <div class="gate"><b>dbt tests</b>keys, grain, accepted values, relationships, reconciliation</div>
  <div class="gate"><b>pytest</b>synthetic fixtures only, never SPARCS extracts</div>
  <div class="gate"><b>Parity suite</b>dbt marts match the legacy SQL marts exactly</div>
  <div class="gate"><b>XmR control limits</b>in Python, on series built by dbt</div>
  <div class="gate"><b>GitHub Actions</b>ruff, pytest and dbt build on every push</div>
</div>
<div class="legend"><span><i></i>local build path</span><span><i class="d"></i>cloud and fallback paths</span></div>
</div></body></html>"""

ARCH_EDGES = [
    ["src", "dl", False],
    ["ing", "dbt", False],
    ["ing", "bq", True],
    ["dbt", "pq", False],
    ["pq", "demo", True],
    ["pq", "app", False],
    ["demo", "cloud", True],
]


def render(page, markup: str, edges, destination: Path) -> None:
    page.set_content(markup, wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.evaluate(EDGE_JS, edges)
    page.locator("#canvas").screenshot(path=str(destination))
    print(f"wrote {destination.relative_to(ROOT)}")


def main() -> int:
    if not MANIFEST.exists():
        print("Run `dbt parse --profiles-dir .` in sparcs_dbt/ first.", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    columns, edges, labels = load_lineage()
    test_count = sum(
        1
        for n in json.loads(MANIFEST.read_text(encoding="utf-8"))["nodes"].values()
        if n["resource_type"] == "test"
    )
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1960, "height": 1000}, device_scale_factor=2)
        render(
            page,
            ARCH_HTML % {"css": BASE_CSS},
            ARCH_EDGES,
            OUT_DIR / "architecture.png",
        )
        render(
            page,
            lineage_html(columns, labels, test_count),
            [[a, b, False] for a, b in edges],
            OUT_DIR / "dbt_lineage.png",
        )
        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
