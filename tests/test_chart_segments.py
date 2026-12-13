"""Yearly line charts break at missing years instead of drawing through them."""

from __future__ import annotations

from app.components import charts


def test_consecutive_years_stay_one_solid_run() -> None:
    solid_x, solid_y, gap_x, gap_y = charts._year_segments([2019, 2020, 2021], [1.0, 2.0, 3.0])
    assert solid_x == [2019, 2020, 2021]
    assert solid_y == [1.0, 2.0, 3.0]
    assert gap_x == [] and gap_y == []


def test_missing_years_split_the_solid_line_and_add_a_bridge() -> None:
    solid_x, solid_y, gap_x, gap_y = charts._year_segments([2009, 2011, 2024], [5.4, 5.5, 5.7])
    assert solid_x == [2009, None, 2011, None, 2024]
    assert solid_y == [5.4, None, 5.5, None, 5.7]
    assert gap_x == [2009, 2011, None, 2011, 2024, None]
    assert gap_y == [5.4, 5.5, None, 5.5, 5.7, None]


def test_non_year_axis_is_returned_unchanged() -> None:
    solid_x, solid_y, gap_x, gap_y = charts._year_segments(["a", "b"], [1.0, 2.0])
    assert (solid_x, solid_y, gap_x, gap_y) == (["a", "b"], [1.0, 2.0], [], [])


def test_line_chart_adds_a_dotted_bridge_only_when_years_are_missing() -> None:
    dense = charts.line_chart([2022, 2023, 2024], [1.0, 2.0, 3.0])
    sparse = charts.line_chart([2009, 2011, 2024], [1.0, 2.0, 3.0])
    assert len(dense.data) == 1
    assert len(sparse.data) == 2
    assert sparse.data[1].line.dash == "dot"
