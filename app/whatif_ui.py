"""What-if page layout: each lever's two curves and its slider share one width and line up.

The plot area of both curves runs from CHART_LEFT px (after the y-axis) to CHART_RIGHT px short of the
right edge. The slider's track is inset by the same amounts, so the handle sits under the dotted line.
Tune the pixel constants below if the handle is a few pixels off at either end.

Streamlit, Altair and pandas are imported inside the functions, so the constants and css() are testable
without them.
"""
from __future__ import annotations

from app import curves, whatif

CONTROL_WIDTH = "100%"  # the curves and slider of a lever fill their column; use e.g. "80%" to narrow them
CHART_LEFT = 116        # px reserved for the y-axis (above what the labels need, so it is exact on both curves)
CHART_RIGHT = 16        # px of space after the plot area
SLIDER_INSET = 4        # px the slider's track starts inside its own box; subtracted so the track matches the plot
SLIDER_LEFT_SHIFT = 20  # extra px the slider's left end is moved to the right (the right end stays put)
TOP_HEIGHT = 150        # px, total tax curve
BOTTOM_HEIGHT = 130     # px, tax on the next dollar curve


def css() -> str:
    """Make each lever's curves and slider one width, and pad the slider so its track spans the plot area."""
    levers = ", ".join(f".st-key-wi_lever_{lever}" for lever in curves.LEVERS)
    sliders = [f".st-key-{key}" for key in whatif.SLIDER_KEYS.values()]
    labels = ", ".join(f'{s} [data-testid="stWidgetLabel"]' for s in sliders)
    left = CHART_LEFT - SLIDER_INSET + SLIDER_LEFT_SHIFT
    right = CHART_RIGHT - SLIDER_INSET
    return (f"{levers} {{ width: {CONTROL_WIDTH} !important; gap: 0.25rem; }}\n"
            f"{', '.join(sliders)} {{ box-sizing: border-box; padding-left: {left}px !important; "
            f"padding-right: {right}px !important; }}\n"
            f"{labels} {{ margin-left: -{left}px; width: calc(100% + {left}px) !important; }}")


def curve_charts(colors: dict, analysis: dict, current: int, current_tax, low: int, high: int) -> None:
    """Total tax across the lever's range, then the tax on the next dollar, as two single-view charts.

    Single views (unlike a vconcat) fill their container's width. Each spans exactly [low, high], reserves
    CHART_LEFT px for its y-axis and CHART_RIGHT px on the right, and carries the same dotted marker.
    """
    import altair as alt
    import pandas as pd
    import streamlit as st

    navy, bronze = colors["navy"], colors["bronze"]
    data = pd.DataFrame(analysis["points"], columns=["amount", "tax", "marginal", "ss"])
    domain = alt.Scale(domain=[low, high], nice=False)
    padding = {"left": 0, "right": CHART_RIGHT, "top": 4, "bottom": 4}
    tips = [alt.Tooltip("amount:Q", format="$,.0f", title="Amount"), alt.Tooltip("tax:Q", format="$,.0f", title="Total tax"),
            alt.Tooltip("marginal:Q", format=".1%", title="Tax on the next dollar")]
    here = pd.DataFrame({"amount": [current], "tax": [float(current_tax)]})
    marker = alt.X("amount:Q", scale=domain)

    line = alt.Chart(data).mark_line(color=navy).encode(
        x=alt.X("amount:Q", title=None, axis=alt.Axis(format="$,.0f"), scale=domain),
        y=alt.Y("tax:Q", title="Total tax", axis=alt.Axis(format="$,.0f", minExtent=CHART_LEFT),
                scale=alt.Scale(zero=False)), tooltip=tips)
    rule = alt.Chart(here).mark_rule(color=bronze, strokeDash=[4, 3]).encode(x=marker)
    dot = alt.Chart(here).mark_point(color=bronze, filled=True, size=110).encode(x=marker, y="tax:Q")
    top = alt.layer(line, rule, dot).properties(height=TOP_HEIGHT, padding=padding).configure_view(strokeWidth=0)

    rates = data.dropna(subset=["marginal"])
    if len(rates):  # the rate goes negative where an extra dollar of deductions saves tax, so keep that in view
        ceiling = max(0.1, float(rates["marginal"].max()) * 1.1)
        floor = min(0.0, float(rates["marginal"].min()) * 1.1)
    else:
        floor, ceiling = 0.0, 0.4
    steps = alt.Chart(rates).mark_line(color=bronze, interpolate="step-after").encode(
        x=alt.X("amount:Q", title="Amount added (+) or removed (-)", axis=alt.Axis(format="$,.0f"), scale=domain),
        y=alt.Y("marginal:Q", title="Tax on next $", axis=alt.Axis(format="%", minExtent=CHART_LEFT),
                scale=alt.Scale(domain=[floor, ceiling], nice=True)),
        tooltip=tips)
    marker_low = alt.Chart(here).mark_rule(color=bronze, strokeDash=[4, 3]).encode(x=marker)
    bottom = alt.layer(steps, marker_low).properties(height=BOTTOM_HEIGHT, padding=padding).configure_view(strokeWidth=0)

    st.altair_chart(top, use_container_width=True)
    st.altair_chart(bottom, use_container_width=True)
