"""Styled Plotly builders: white cards, recessive grids, thin marks, rich hover."""

from __future__ import annotations

import sys
from collections.abc import Mapping
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from app.components.theme import (
    ACCENT,
    ALERT,
    BORDER,
    FONT_STACK,
    GRID,
    MUTED,
    PAYER_COLORS,
    SERIES,
    TEXT,
)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.control_charts import XmRResult  # noqa: E402

LINE_COLOR = SERIES[0]

pio.templates["bi"] = go.layout.Template(
    layout=go.Layout(
        font={"family": FONT_STACK, "size": 12.5, "color": TEXT},
        colorway=SERIES,
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin={"l": 8, "r": 16, "t": 28, "b": 8},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "font": {"size": 12, "color": MUTED},
        },
        hoverlabel={
            "font": {"family": FONT_STACK, "size": 12.5, "color": TEXT},
            "bgcolor": "white",
            "bordercolor": BORDER,
        },
        xaxis={
            "linecolor": BORDER,
            "tickfont": {"color": MUTED},
            "ticks": "",
            "zeroline": False,
        },
        yaxis={
            "gridcolor": GRID,
            "tickfont": {"color": MUTED},
            "zeroline": False,
            "showline": False,
        },
        bargap=0.28,
        bargroupgap=0.08,
    )
)
pio.templates.default = "bi"


def _finish(
    fig: go.Figure, y_prefix: str = "", y_pct: bool = False, x_dtick: int | None = None
) -> go.Figure:
    fig.update_layout(
        xaxis={"showgrid": False, "dtick": x_dtick},
        yaxis={
            "gridcolor": GRID,
            "tickprefix": y_prefix,
            **({"tickformat": ".0%"} if y_pct else {}),
        },
        hovermode="x unified",
        showlegend=False,
    )
    return fig


def _value_format(y_prefix: str, y_pct: bool) -> str:
    """d3 format for hover text."""
    if y_pct:
        return ".1%"
    return ",.0f" if y_prefix == "$" else ",.2~f"


def _value_label(value: float, y_prefix: str, y_pct: bool) -> str:
    """Python-side label for the latest point (d3's `~` is not Python syntax)."""
    if pd.isna(value):
        return ""
    if y_pct:
        return f"{value:.1%}"
    if y_prefix == "$" or float(value).is_integer():
        return f"{y_prefix}{value:,.0f}"
    return f"{y_prefix}{value:,.2f}"


def _year_segments(x_values: list, y_values: list) -> tuple[list, list, list, list]:
    """Split a yearly series into solid runs and dotted bridges over missing years.

    A straight line across absent years implies data that does not exist, so
    consecutive years are joined solid and gaps of more than one year are
    joined with a thin dotted bridge. Non-integer x values are returned as one
    solid run.
    """
    try:
        is_yearly = bool(x_values) and all(float(v).is_integer() for v in x_values)
    except (TypeError, ValueError):
        is_yearly = False
    if not is_yearly:
        return x_values, y_values, [], []
    solid_x: list = []
    solid_y: list = []
    gap_x: list = []
    gap_y: list = []
    for index, (x_value, y_value) in enumerate(zip(x_values, y_values, strict=True)):
        if index and int(x_value) - int(x_values[index - 1]) > 1:
            solid_x.append(None)
            solid_y.append(None)
            gap_x += [x_values[index - 1], x_value, None]
            gap_y += [y_values[index - 1], y_value, None]
        solid_x.append(x_value)
        solid_y.append(y_value)
    return solid_x, solid_y, gap_x, gap_y


def _gap_bridge(gap_x: list, gap_y: list) -> go.Scatter:
    return go.Scatter(
        x=gap_x,
        y=gap_y,
        mode="lines",
        line={"color": LINE_COLOR, "width": 1.25, "dash": "dot"},
        hoverinfo="skip",
        showlegend=False,
        connectgaps=False,
    )


def line_chart(
    x, y, y_prefix: str = "", x_dtick: int | None = None, y_pct: bool = False
) -> go.Figure:
    """Single series: thin line, ringed markers, the latest value labeled."""
    x_values, y_values = list(x), list(y)
    value_format = _value_format(y_prefix, y_pct)
    solid_x, solid_y, gap_x, gap_y = _year_segments(x_values, y_values)
    fig = go.Figure(
        go.Scatter(
            x=solid_x,
            y=solid_y,
            connectgaps=False,
            mode="lines+markers",
            line={"color": LINE_COLOR, "width": 2.25},
            marker={"size": 8, "color": LINE_COLOR, "line": {"width": 2, "color": "white"}},
            hovertemplate=f"%{{x}}<br><b>{y_prefix}%{{y:{value_format}}}</b><extra></extra>",
        )
    )
    if gap_x:
        fig.add_trace(_gap_bridge(gap_x, gap_y))
    if x_values:
        fig.add_annotation(
            x=x_values[-1],
            y=y_values[-1],
            text=f"<b>{_value_label(y_values[-1], y_prefix, y_pct)}</b>",
            showarrow=False,
            xanchor="right",
            yshift=16,
            font={"color": ACCENT, "size": 12},
        )
    fig.update_layout(height=320)
    finished = _finish(fig, y_prefix=y_prefix, y_pct=y_pct, x_dtick=x_dtick)
    # Compact ticks (50k, 2.3M, 5.6) and one decimal on shares, so ticks
    # never repeat; a flat series gets a padded range instead of 0.0005 steps.
    finished.update_yaxes(tickformat=".1%" if y_pct else ".3~s", automargin=True)
    numeric = [float(v) for v in y_values if not pd.isna(v)]
    if numeric and max(numeric) == min(numeric):
        pad = abs(numeric[0]) * 0.05 or 1.0
        finished.update_yaxes(range=[numeric[0] - pad, numeric[0] + pad])
    finished.update_layout(hovermode="closest")
    return finished


def stacked_share_bar(
    pivot: pd.DataFrame, colors: Mapping[str, str] | None = None, x_dtick: int | None = None
) -> go.Figure:
    palette = colors or PAYER_COLORS
    fig = go.Figure()
    for column in pivot.columns:
        fig.add_trace(
            go.Bar(
                x=pivot.index,
                y=pivot[column],
                name=str(column),
                marker_color=palette.get(str(column), MUTED),
                marker_line={"width": 1, "color": "white"},
                hovertemplate=f"{column}: %{{y:.1%}}<extra>%{{x}}</extra>",
            )
        )
    fig.update_layout(barmode="stack")
    finished = _finish(fig, y_pct=True, x_dtick=x_dtick)
    # Single-series stacks (one share column) need no legend; payer mixes do.
    finished.update_layout(showlegend=len(pivot.columns) > 1)
    return finished


def grouped_share_bars(
    categories, series: dict[str, list], colors: Mapping[str, str] | None = None
) -> go.Figure:
    """Side-by-side shares; colors default to the categorical slots in order."""
    palette = colors or {name: SERIES[index] for index, name in enumerate(series)}
    fig = go.Figure()
    for name, values in series.items():
        fig.add_trace(
            go.Bar(
                x=categories,
                y=values,
                name=name,
                marker_color=palette[name],
                marker_cornerradius=4,
                hovertemplate=f"{name}: %{{y:.1%}}<extra>%{{x}}</extra>",
            )
        )
    tallest = max(max(values) for values in series.values())
    fig.update_layout(
        barmode="group",
        showlegend=True,
        # Headroom so the top tick and bar labels never clip.
        yaxis={"range": [0, min(1.0, tallest * 1.15)]},
    )
    finished = _finish(fig, y_pct=True)
    # _finish hides legends for single series; two series need one.
    finished.update_layout(showlegend=True)
    return finished


def horizontal_stacked_share(
    pivot: pd.DataFrame, colors: Mapping[str, str] | None = None
) -> go.Figure:
    """Row-per-category stacked shares; readable for long DRG labels."""
    palette = colors or PAYER_COLORS
    fig = go.Figure()
    for column in pivot.columns:
        fig.add_trace(
            go.Bar(
                y=pivot.index,
                x=pivot[column],
                name=str(column),
                orientation="h",
                marker_color=palette.get(str(column), MUTED),
                marker_line={"width": 1, "color": "white"},
                hovertemplate=f"{column}: %{{x:.1%}}<extra></extra>",
            )
        )
    fig.update_layout(
        barmode="stack",
        showlegend=len(pivot.columns) > 1,
        height=max(360, 34 * len(pivot.index) + 90),
        margin={"l": 10, "r": 10, "t": 30, "b": 10},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02},
        xaxis={"tickformat": ".0%", "gridcolor": GRID},
        yaxis={"autorange": "reversed", "showgrid": False},
        hovermode="y unified",
    )
    return fig


def horizontal_ranked_bar(labels, values, y_prefix: str = "") -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            marker_color=LINE_COLOR,
            marker_cornerradius=4,
            hovertemplate=f"%{{y}}<br><b>{y_prefix}%{{x:,.0f}}</b><extra></extra>",
        )
    )
    fig.update_layout(
        xaxis={"gridcolor": GRID, "tickprefix": y_prefix, "title": None},
        yaxis={"title": None},
        margin={"l": 10, "r": 10, "t": 10, "b": 10},
    )
    return fig


def bubble_scatter(
    x,
    y,
    size,
    text,
    median_x: float,
    median_y: float,
    x_title: str,
    y_title: str,
    median_label: str = "selected data median",
) -> go.Figure:
    sizeref = 2.0 * max(size) / (55**2)
    fig = go.Figure(
        go.Scatter(
            x=x,
            y=y,
            mode="markers",
            marker={
                "size": size,
                "sizeref": sizeref,
                "sizemode": "area",  # sizeref above is the area formula
                "sizemin": 6,
                "color": LINE_COLOR,
                "opacity": 0.72,
                "line": {"width": 1.5, "color": "white"},
            },
            text=text,
            hovertemplate="%{text}<br>"
            + x_title
            + ": %{x:.1f}<br>"
            + y_title
            + ": %{y:,.0f}<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_vline(
        x=median_x,
        line={"dash": "dash", "color": MUTED},
        annotation_text=median_label,
        annotation_font_color=MUTED,
    )
    fig.add_hline(
        y=median_y,
        line={"dash": "dash", "color": MUTED},
        annotation_text=median_label,
        annotation_font_color=MUTED,
        annotation_position="right",
    )
    fig.update_layout(
        xaxis={"title": x_title, "gridcolor": GRID},
        yaxis={"title": y_title, "gridcolor": GRID, "tickprefix": "$"},
    )
    return fig


def control_chart(
    series: Mapping[int, float],
    result: XmRResult,
    y_prefix: str = "",
    x_dtick: int = 2,
) -> go.Figure:
    years = sorted(series)
    solid_x, solid_y, gap_x, gap_y = _year_segments(years, [series[year] for year in years])
    fig = go.Figure(
        go.Scatter(
            x=solid_x,
            y=solid_y,
            connectgaps=False,
            mode="lines+markers",
            line={"color": LINE_COLOR, "width": 2.25},
            marker={"size": 8, "color": LINE_COLOR, "line": {"width": 2, "color": "white"}},
            showlegend=False,
        )
    )
    if gap_x:
        fig.add_trace(_gap_bridge(gap_x, gap_y))
    if result.upper_control_limit is not None:
        for value, label, color in [
            (result.center_line, "Centerline (baseline mean)", MUTED),
            (result.upper_control_limit, "Upper control limit", ALERT),
            (result.lower_control_limit, "Lower control limit", ALERT),
        ]:
            fig.add_hline(
                y=value,
                line={"dash": "dash", "color": color, "width": 1.2},
                annotation_text=f"{label}: {y_prefix}{value:,.2f}",
                annotation_font_color=color,
                annotation_position="right",
            )
    for year in result.excluded_years:
        fig.add_vrect(
            x0=year - 0.5,
            x1=year + 0.5,
            fillcolor="#F1F3F2",
            line_width=0,
            annotation_text=f"{year} excluded from baseline",
            annotation_font_color=MUTED,
        )
    return _finish(fig, y_prefix=y_prefix, x_dtick=x_dtick)
