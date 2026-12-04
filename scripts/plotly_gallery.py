"""Render every theme's plotly template into assets/gallery/plotly/<theme>.{svg,png}.

The panels follow scripts/gallery.py. Plotly cycles colors across the whole
figure, so each panel picks its cycle colors to restart the cycle the way
matplotlib does per axes. kaleido drives Chrome, so set BROWSER_PATH when Chrome
is not on PATH.
"""

import re
from pathlib import Path

import numpy as np
from matplotlib.colors import to_rgba
from plotly.subplots import make_subplots

import poikilos as pk
from poikilos import plotly as pkp

OUT = Path(__file__).resolve().parent.parent / "assets" / "gallery" / "plotly"
PANELS = [
    ["Lines", "Labelled scatter", "Bars"],
    ["Histograms", "Heatmap", "Boxplot"],
    ["Error bars", "Band", "Dense line"],
]
CATEGORICAL = {(1, 3): "x", (2, 2): "xy", (2, 3): "x"}


def translucent(color, alpha):
    red, green, blue, _ = (round(255 * c) for c in to_rgba(color))
    return f"rgba({red}, {green}, {blue}, {alpha})"


def write_svg(fig, path):
    """Write fig as SVG with plotly.js's random figure id pinned, so reruns match."""
    svg = fig.to_image(format="svg").decode()
    uid = re.search(r'<defs id="defs-(\w+)"', svg)[1]
    path.write_text(re.sub(rf'((?:id="|#)[a-z-]*){uid}', r"\1fig", svg))


def draw(fig, cycle, look, rng):
    mode = "lines+markers" if look == "lilaq" else "lines"
    x = np.linspace(0, 10, 21)

    for k in range(3):
        fig.add_scatter(
            x=x,
            y=3 * np.exp(-x / (k + 2)),
            mode=mode,
            line_color=cycle[k],
            marker_color=cycle[k],
            name=f"series {k}",
            row=1,
            col=1,
        )
    fig.update_xaxes(title_text="time (s)", row=1, col=1)
    fig.update_yaxes(title_text="signal", row=1, col=1)

    xs, ys = rng.uniform(0, 1, (2, 8))
    names = ["HepG2", "K562", "A549", "H1", "HeLa", "MCF-7", "GM12878", "IMR-90"]
    fig.add_scatter(
        x=xs,
        y=ys,
        mode="markers+text",
        marker_color=cycle[0],
        text=names,
        textposition="top center",
        cliponaxis=False,
        showlegend=False,
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="x", row=1, col=2)
    fig.update_yaxes(title_text="y", range=[-0.1, 1.15], row=1, col=2)

    fig.add_bar(
        x=list("abcd"),
        y=[3.2, 1.4, 4.8, 2.6],
        marker_color=cycle[:4],
        width=0.8,
        showlegend=False,
        row=1,
        col=3,
    )
    fig.update_yaxes(title_text="count", row=1, col=3)

    for k, shift in enumerate((0, 1.5)):
        fig.add_histogram(
            x=rng.normal(shift, 1, 500),
            marker_color=cycle[k],
            xbins={"start": -3, "end": 5, "size": 0.5},
            opacity=0.7,
            showlegend=False,
            row=2,
            col=1,
        )
    fig.update_xaxes(title_text="value", row=2, col=1)
    fig.update_yaxes(title_text="count", row=2, col=1)

    domain = fig.layout.xaxis5.domain
    fig.add_heatmap(
        z=rng.uniform(0, 1, (4, 6)),
        x=list("ABCDEF"),
        y=list("wxyz"),
        colorbar={"x": domain[1] + 0.01, "y": 0.5, "len": 0.3, "thickness": 10},
        row=2,
        col=2,
    )
    fig.update_yaxes(autorange="reversed", row=2, col=2)

    for name, mean in zip(("ctrl", "drug", "both"), (0, 1, 0.5)):
        fig.add_box(
            y=rng.normal(mean, 1, 40),
            name=name,
            boxmean=True,
            marker_color=cycle[0],
            showlegend=False,
            row=2,
            col=3,
        )
    fig.update_yaxes(title_text="score", row=2, col=3)

    fig.add_scatter(
        x=x[::2],
        y=x[::2] * 0.8 + 1,
        error_y={"type": "constant", "value": 0.8},
        mode=mode,
        line_color=cycle[0],
        marker_color=cycle[0],
        showlegend=False,
        row=3,
        col=1,
    )
    fig.update_xaxes(title_text="dose", row=3, col=1)
    fig.update_yaxes(title_text="response", row=3, col=1)

    mean = np.sin(x / 2)
    fig.add_scatter(
        x=np.concatenate([x, x[::-1]]),
        y=np.concatenate([mean + 0.3, (mean - 0.3)[::-1]]),
        fill="toself",
        fillcolor=translucent(cycle[0], 0.3),
        line_width=0,
        hoverinfo="skip",
        showlegend=False,
        row=3,
        col=2,
    )
    fig.add_scatter(x=x, y=mean, line_color=cycle[0], showlegend=False, row=3, col=2)
    fig.update_xaxes(title_text="time (s)", row=3, col=2)
    fig.update_yaxes(title_text="signal", row=3, col=2)

    fig.add_scatter(
        y=np.cumsum(rng.normal(0, 1, 2000)),
        line_color=cycle[0],
        showlegend=False,
        row=3,
        col=3,
    )
    fig.update_xaxes(title_text="step", row=3, col=3)
    fig.update_yaxes(title_text="walk", row=3, col=3)


def render(theme):
    look, palette = pk.THEMES[theme]
    template = pkp.template(theme)
    fig = make_subplots(
        rows=3,
        cols=3,
        subplot_titles=[title for row in PANELS for title in row],
        horizontal_spacing=0.13,
        vertical_spacing=0.13,
    )
    draw(fig, pk.PALETTES[palette].cycle, look, np.random.default_rng(0))
    fig.update_xaxes(showgrid=False, row=2, col=2)
    fig.update_yaxes(showgrid=False, row=2, col=2)
    if look == "chalk":
        # Heatmaps hide their axis lines and the colorbar's outline, as in the
        # matplotlib gallery.
        fig.update_xaxes(showline=False, row=2, col=2)
        fig.update_yaxes(showline=False, row=2, col=2)
        fig.update_traces(colorbar_outlinewidth=0, selector={"type": "heatmap"})
    for (row, col), axes in CATEGORICAL.items() if look == "chalk" else ():
        if "x" in axes:
            fig.update_xaxes(showgrid=False, row=row, col=col)
        if "y" in axes:
            fig.update_yaxes(showgrid=False, row=row, col=col)
    # make_subplots writes a fixed 16 px font into each subplot title.
    fig.update_annotations(font=template.layout.title.font.to_plotly_json())
    fig.update_layout(
        template=template,
        title={"text": theme, "y": 0.99, "yanchor": "top"},
        barmode="overlay",
        width=960,
        height=720,
        margin_t=70,
    )
    for i, trace in enumerate(fig.data):
        trace.uid = str(i)
    OUT.mkdir(parents=True, exist_ok=True)
    write_svg(fig, OUT / f"{theme}.svg")
    fig.write_image(OUT / f"{theme}.png", scale=2)
    print(f"wrote {OUT / theme}.{{svg,png}}")


def main():
    for theme in pk.THEMES:
        render(theme)


if __name__ == "__main__":
    main()
