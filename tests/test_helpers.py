import datetime as dt
import warnings
from itertools import combinations, pairwise

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib.colors import to_hex, to_rgb, to_rgba
from matplotlib.markers import CapStyle
from matplotlib.patches import BoxStyle
from matplotlib.ticker import NullLocator
from matplotlib.transforms import Bbox

import poikilos as pk
from poikilos import (
    colorbar,
    despine,
    fit_legend,
    label_points,
    save_figure,
    trim_spines,
    zero_line,
)


@pytest.fixture(autouse=True)
def theme():
    # Label placement depends on text widths; a bundled font keeps it the same everywhere.
    with pk.context("rose-pine", rc={"font.sans-serif": ["DejaVu Sans"]}):
        yield


def test_save_figure_writes_svg_and_png(tmp_path):
    fig = plt.figure()
    written = save_figure(fig, tmp_path / "sub" / "plot")
    assert [p.name for p in written] == ["plot.svg", "plot.png"]
    assert all(p.stat().st_size > 0 for p in written)
    plt.close(fig)


def test_save_figure_writes_the_given_formats(tmp_path):
    fig = plt.figure()
    written = save_figure(fig, tmp_path / "plot.svg", formats=("pdf", "png"))
    assert [p.name for p in written] == ["plot.pdf", "plot.png"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plot.pdf", "plot.png"]
    plt.close(fig)


@pytest.mark.parametrize("fmt", ["svg", "pdf", "png", "jpg"])
def test_save_figure_writes_no_date(tmp_path, monkeypatch, fmt):
    # matplotlib stamps SVG and PDF files with this date when it is set.
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    saved = []
    for epoch in ("0", "1000000000"):
        monkeypatch.setenv("SOURCE_DATE_EPOCH", epoch)
        saved.append(save_figure(fig, tmp_path / epoch, formats=(fmt,))[0])
    first, second = (p.read_bytes() for p in saved)
    assert first == second
    plt.close(fig)


def _axes_sizes(fig):
    fig.draw_without_rendering()
    return np.array([ax.bbox.size for ax in fig.axes]) / fig.dpi


@pytest.mark.parametrize(
    "add_legend",
    [
        lambda fig, ax: fig.legend(loc="outside right upper"),
        lambda fig, ax: fig.legend(loc="outside lower center", ncols=3),
        lambda fig, ax: ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1)),
    ],
)
@pytest.mark.parametrize("ncols", [1, 2])
def test_fit_legend_keeps_the_axes_size(add_legend, ncols):
    # Constrained layout kept the figure size and took the legend's room from the
    # axes, so a square plot became a tall or wide rectangle.
    def figure():
        fig, axes = plt.subplots(1, ncols, figsize=(4 * ncols, 4), squeeze=False)
        for i in range(3):
            axes[0, -1].plot([0, 1], [0, i], label=f"series {i}")
        return fig, axes[0, -1]

    bare, _ = figure()
    fig, ax = figure()
    add_legend(fig, ax)
    fit_legend(fig)
    assert _axes_sizes(fig) == pytest.approx(_axes_sizes(bare), abs=0.01)
    assert fig.get_size_inches().prod() > bare.get_size_inches().prod()
    plt.close("all")


@pytest.mark.parametrize(
    "fix_aspect",
    [lambda ax: ax.set_box_aspect(1), lambda ax: ax.set_aspect("equal")],
)
def test_fit_legend_grows_only_the_width_for_fixed_aspect_axes(fix_aspect):
    # The fixed aspect shrank the axes height with the width, and fit_legend grew
    # the figure height too, leaving blank bands above and below the axes.
    def figure():
        fig, ax = plt.subplots(figsize=(4, 4))
        fix_aspect(ax)
        ax.plot([0, 1], [0, 1], label="a long legend label")
        return fig, ax

    bare, _ = figure()
    fig, ax = figure()
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1))
    fit_legend(fig)
    assert fig.get_size_inches()[1] == pytest.approx(4, abs=0.01)
    assert _axes_sizes(fig) == pytest.approx(_axes_sizes(bare), abs=0.01)
    plt.close("all")


@pytest.mark.parametrize(
    ("width", "legend_axes"),
    [
        pytest.param(12, 1, id="legend-right-of-grid"),
        pytest.param(8, 0, id="legend-between-axes"),
    ],
)
@pytest.mark.parametrize("fixed", [0, 1])
def test_fit_legend_keeps_each_axes_size_in_a_mixed_grid(width, legend_axes, fixed):
    def make():
        fig, axes = plt.subplots(1, 2, figsize=(width, 4))
        axes[fixed].set_box_aspect(1)
        for ax in axes:
            ax.plot([0, 1], [0, 1], label="a long legend label")
        return fig

    bare = make()
    fig = make()
    fig.axes[legend_axes].legend(loc="upper left", bbox_to_anchor=(1.02, 1))
    fit_legend(fig)
    assert _axes_sizes(fig) == pytest.approx(_axes_sizes(bare), abs=0.01)
    plt.close("all")


@pytest.mark.parametrize("image", [False, True])
def test_fit_legend_keeps_the_axes_size_next_to_a_colorbar(image):
    def make():
        fig, ax = plt.subplots(figsize=(5, 4))
        if image:
            mappable = ax.imshow(np.arange(4).reshape(2, 2))
        else:
            mappable = ax.scatter([0, 1], [0, 1], c=[0, 1])
        ax.plot([0, 1], [0, 1], label="a long legend label")
        fig.colorbar(mappable, ax=ax)
        return fig, ax

    bare, _ = make()
    fig, ax = make()
    ax.legend(loc="upper left", bbox_to_anchor=(1.3, 1))
    fit_legend(fig)
    assert _axes_sizes(fig) == pytest.approx(_axes_sizes(bare), abs=0.01)
    assert fig.get_figheight() == pytest.approx(4, abs=0.01)
    plt.close("all")


def test_fit_legend_leaves_a_figure_without_outside_legends():
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.plot([0, 1], [0, 1], label="a")
    ax.legend()
    fit_legend(fig)
    assert tuple(fig.get_size_inches()) == (4, 4)
    plt.close(fig)


def test_despine_numeric_axis_ends_on_ticks():
    fig, ax = plt.subplots()
    ax.plot([0.3, 9.2], [1.1, 7.7])
    despine(ax)
    for (lo, hi), ticks, (dmin, dmax) in [
        (ax.get_xlim(), ax.get_xticks(), (0.3, 9.2)),
        (ax.get_ylim(), ax.get_yticks(), (1.1, 7.7)),
    ]:
        assert (lo, hi) == (ticks[0], ticks[-1])
        assert lo <= dmin and hi >= dmax
    assert tuple(ax.spines["bottom"].get_bounds()) == ax.get_xlim()
    assert tuple(ax.spines["left"].get_bounds()) == ax.get_ylim()
    assert not ax.spines["top"].get_visible() and not ax.spines["right"].get_visible()
    assert ax.spines["left"].get_position() == ("outward", 10)
    plt.close(fig)


def test_despine_offset_moves_both_spines():
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    despine(ax, offset=7.5)
    for side in ("left", "bottom"):
        assert ax.spines[side].get_position() == ("outward", 7.5)
    plt.close(fig)


def test_despine_date_axis():
    fig, ax = plt.subplots()
    start = dt.datetime(2026, 8, 27, tzinfo=dt.UTC)
    days = [start + dt.timedelta(days=i) for i in range(30)]
    ax.plot(days, range(30))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    despine(ax)
    lo, hi = ax.get_xlim()
    ticks = ax.get_xticks()
    assert (lo, hi) == (mdates.date2num(days[0]), mdates.date2num(days[-1]))
    assert (ticks[0], ticks[-1]) == (lo, hi)
    assert tuple(ax.spines["bottom"].get_bounds()) == (lo, hi)
    assert all(mdates.num2date(t).weekday() == 0 for t in ticks[1:-1])
    plt.close(fig)


def edge_marker_pixels(ax, point, color):
    """Count ``color`` pixels just outside and just inside the axes' left edge at ``point``."""
    fig = ax.figure
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    x, y = ax.transData.transform(point)
    col, row = round(x), round(img.shape[0] - y)
    match = (np.abs(img - np.array(to_rgb(color)) * 255) < 40).all(axis=-1)
    rows = slice(row - 20, row + 20)
    return match[rows, col - 20 : col].sum(), match[rows, col : col + 20].sum()


def test_despine_does_not_clip_edge_markers():
    fig, ax = plt.subplots(figsize=(3, 2), dpi=300)
    (line,) = ax.plot([0, 1, 2, 3], [0, 1, 4, 9], marker="o", markersize=8, linewidth=3)
    despine(ax)
    assert line.get_clip_on() is False
    outside, inside = edge_marker_pixels(ax, (0, 0), line.get_color())
    assert inside > 0
    assert outside > 0.5 * inside
    plt.close(fig)


def test_despine_keeps_clipping_when_limits_crop_data():
    fig, ax = plt.subplots()
    (line,) = ax.plot([0, 1, 2, 3], [0, 1, 4, 9])
    ax.set_xlim(1, 2)
    despine(ax)
    assert line.get_clip_on() is True
    plt.close(fig)


def test_despine_unclips_within_explicit_limits():
    fig, ax = plt.subplots()
    (line,) = ax.plot([0, 1, 2, 3], [0, 1, 4, 9])
    ax.set_ylim(0, 10)
    despine(ax)
    assert line.get_clip_on() is False
    plt.close(fig)


@pytest.mark.parametrize("share", ["sharex", "sharey"])
def test_despine_unclips_every_shared_axes(share):
    # Setting limits on one axes turns autoscaling off on the axes sharing them.
    fig, axes = plt.subplots(1, 2, **{share: True})
    lines = [ax.plot([0, 1, 2, 3], [0, 1, 4, 9], marker="o")[0] for ax in axes]
    for ax in axes:
        despine(ax)
    assert [line.get_clip_on() for line in lines] == [False, False]
    plt.close(fig)


@pytest.mark.parametrize(
    "draw",
    [
        lambda ax: ax.bar([0, 1], [1e7, 1e5]),
        lambda ax: ax.errorbar([1, 2], [10, 1e3], yerr=20),
    ],
    ids=["bar", "errorbar"],
)
def test_despine_keeps_clipping_when_a_log_axis_drops_data(draw):
    # A log axis leaves values <= 0 out of its limits. Unclipped, a bar's base at 0
    # drew 90,000 px below the axes and collapsed constrained layout.
    fig, ax = plt.subplots(figsize=(6, 3.5))
    draw(ax)
    ax.set_yscale("log")
    despine(ax)
    fig.canvas.draw()
    assert all(a.get_clip_on() for a in [*ax.lines, *ax.collections, *ax.patches])
    assert ax.get_tightbbox(fig.canvas.get_renderer()).y0 >= 0
    plt.close(fig)


def test_despine_unclips_positive_data_on_a_log_axis():
    fig, ax = plt.subplots()
    (line,) = ax.plot([1, 2, 3], [10, 1e3, 1e4], marker="o")
    ax.set_yscale("log")
    despine(ax)
    assert line.get_clip_on() is False
    plt.close(fig)


def test_despine_keeps_inverted_axis():
    fig, ax = plt.subplots()
    ax.imshow(np.arange(12).reshape(3, 4))
    despine(ax)
    assert ax.yaxis_inverted()
    plt.close(fig)


def test_despine_categorical_y_drops_left_spine():
    fig, ax = plt.subplots()
    ax.barh(["a", "b", "c"], [3.2, 1.0, 7.5])
    despine(ax, categorical_y=True)
    assert not ax.spines["left"].get_visible()
    assert all(t.tick1line.get_markersize() == 0 for t in ax.yaxis.get_major_ticks())
    assert ax.get_xlim()[1] >= 7.5
    assert tuple(ax.spines["bottom"].get_bounds()) == ax.get_xlim()
    plt.close(fig)


@pytest.mark.parametrize("axis", ["x", "y"])
def test_despine_keeps_categorical_labels_by_the_data(axis):
    fig, ax = plt.subplots()
    (ax.bar if axis == "x" else ax.barh)(["a", "b", "c"], [3.2, 1.0, 7.5])
    despine(ax, **{f"categorical_{axis}": True})
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    edge = ax.get_window_extent(renderer)
    boxes = [
        t.get_window_extent(renderer) for t in getattr(ax, f"get_{axis}ticklabels")()
    ]
    if axis == "x":
        gap = edge.y0 - max(b.y1 for b in boxes)
    else:
        gap = edge.x0 - max(b.x1 for b in boxes)
    gap *= 72 / fig.dpi
    assert gap == pytest.approx(mpl.rcParams[f"{axis}tick.major.pad"], abs=0.5)
    plt.close(fig)


def test_despine_picks_ticks_for_the_laid_out_axes():
    # Constrained layout shrinks the axes to fit long category labels. Ticks picked
    # for the axes before layout then overlapped.
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.barh(
        ["representative present, below final support threshold", "no peak", "peak"],
        [206000, 82000, 4700],
    )
    despine(ax, categorical_y=True)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = [t.get_window_extent(renderer) for t in ax.get_xticklabels()]
    assert all(a.x1 < b.x0 for a, b in pairwise(boxes))
    plt.close(fig)


def test_despine_keeps_categorical_limits_under_a_twin():
    # A twin refitted the shared axis with its own 5% margin, moving the bars off the spine.
    fig, ax = plt.subplots()
    ax.bar([1, 2, 3], [3.2, 1.0, 7.5])
    despine(ax, categorical_x=True)
    xlim = ax.get_xlim()
    twin = ax.twinx()
    twin.plot([1, 2, 3], [10, 50, 90])
    twin.set_ylim(0, 100)
    assert ax.get_xlim() == xlim
    plt.close(fig)


def test_despine_heatmap_has_no_spines():
    fig, ax = plt.subplots()
    ax.pcolormesh(np.arange(6).reshape(2, 3))
    despine(ax, categorical_x=True, categorical_y=True)
    assert not any(spine.get_visible() for spine in ax.spines.values())
    plt.close(fig)


def test_label_points_leaves_a_gap_between_labels():
    rng = np.random.default_rng(0)
    fig, axes = plt.subplots(1, 4, figsize=(16, 4))
    fig.suptitle("title")
    for ax in axes:
        x, y = rng.normal(0.5, 0.02, 8), rng.normal(0.5, 0.02, 8)
        ax.plot([0.4, 0.6], [0.4, 0.6])
        points = ax.scatter(x, y)
        ax.set_title("panel")
        despine(ax)
        label_points(ax, points, [f"label {i}" for i in range(8)], fontsize=8)
    fig.canvas.draw()
    gap = 2 * fig.dpi / 72
    for ax in axes:
        boxes = [
            t.get_bbox_patch().get_window_extent().padded(gap / 2) for t in ax.texts
        ]
        assert not any(a.overlaps(b) for a, b in combinations(boxes, 2))
    plt.close(fig)


def test_label_points_keeps_labels_off_markers():
    fig, ax = plt.subplots(figsize=(3, 3))
    x, y = np.array([0.5, 0.5, 0.51, 0.52]), np.array([0.5, 0.51, 0.5, 0.52])
    points = ax.scatter(x, y)
    despine(ax)
    texts = label_points(ax, points, ["alpha", "beta", "gamma", "delta"])
    fig.canvas.draw()
    radius = plt.rcParams["lines.markersize"] / 2 * fig.dpi / 72
    for px, py in ax.transData.transform(np.column_stack([x, y])):
        marker = Bbox.from_extents(px - radius, py - radius, px + radius, py + radius)
        assert not any(
            t.get_bbox_patch().get_window_extent().overlaps(marker) for t in texts
        )
    plt.close(fig)


def test_label_points_keeps_labels_off_markers_at_print_dpi():
    # adjustText sizes its pull and move steps in pixels; at 300 dpi its screen-sized
    # defaults pulled labels back onto their own markers on this real figure.
    panels = [
        (
            [0.677, 0.585, 0.722, 0.529, 0.695, 0.592, 0.545, 0.499],
            [0.67, 0.572, 0.722, 0.514, 0.692, 0.571, 0.528, 0.481],
        ),
        (
            [0.24, 0.309, 0.235, 0.263, 0.225, 0.238, 0.244, 0.335],
            [0.247, 0.317, 0.238, 0.269, 0.228, 0.243, 0.25, 0.347],
        ),
        (
            [0.65, 0.637, 0.695, 0.856, 0.627, 0.947, 0.775, 0.614],
            [0.638, 0.588, 0.688, 0.853, 0.601, 0.929, 0.753, 0.562],
        ),
        (
            [0.58, 0.447, 0.664, 0.173, 0.886, 0.125, 0.202, 0.448],
            [0.971, 0.902, 0.994, 0.32, 1.354, 0.196, 0.54, 1.456],
        ),
    ]
    labels = ["HepG2", "MCF-7", "A549", "SK-N-SH", "HeLa-S3", "H1", "K562", "GM12878"]
    fig, axes = plt.subplots(1, 4, figsize=(16, 4), dpi=300)
    fig.suptitle("title")
    scatters = []
    for ax, (x, y) in zip(axes, panels):
        ax.plot([min(x + y), max(x + y)], [min(x + y), max(x + y)], ls="--")
        scatters.append(ax.scatter(x, y))
        ax.set_title("panel")
        despine(ax)
    for ax, points in zip(axes, scatters):
        label_points(ax, points, labels, fontsize=8)
    fig.canvas.draw()
    radius = plt.rcParams["lines.markersize"] / 2 * fig.dpi / 72
    for ax in axes:
        for px, py in ax.transData.transform(ax.collections[0].get_offsets()):
            marker = Bbox.from_extents(
                px - radius, py - radius, px + radius, py + radius
            )
            assert not any(
                t.get_bbox_patch().get_window_extent().overlaps(marker)
                for t in ax.texts
            )
    plt.close(fig)


def test_label_points_boxes_labels_like_the_legend():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.2, 0.8], [0.2, 0.8])
    despine(ax)
    texts = label_points(ax, points, ["alpha", "beta"])
    rc = plt.rcParams
    alpha = rc["legend.framealpha"]
    for text in texts:
        box = text.get_bbox_patch()
        assert isinstance(box.get_boxstyle(), BoxStyle.Round)
        assert np.allclose(box.get_facecolor(), to_rgba(rc["axes.facecolor"], alpha))
    plt.close(fig)


@pytest.mark.parametrize("font", ["DejaVu Sans", "DejaVu Serif"])
@pytest.mark.parametrize("label", ["A549", "HepG2", "ace"])
def test_label_points_centers_labels_in_their_boxes(label, font):
    # Text sits each line on the font's ascent and descent, so a label's space above
    # and below its ink depended on the font and on which letters it has.
    fig, ax = plt.subplots(figsize=(3, 2), dpi=200)
    points = ax.scatter([0.5], [0.5])
    (text,) = label_points(
        ax, points, [label], color="#ff0000", fontsize=20, fontfamily=font
    )
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(int)
    ink = np.flatnonzero(((img[..., 0] > 150) & (img[..., 1:] < 100).all(-1)).any(1))
    box = text.get_bbox_patch().get_window_extent()
    top_gap = ink.min() - (img.shape[0] - box.y1)
    bottom_gap = (img.shape[0] - box.y0) - ink.max()
    assert abs(top_gap - bottom_gap) <= 1 * fig.dpi / 72
    plt.close(fig)


def test_label_points_boxes_labels_on_a_look_without_legend_frames():
    with pk.context("chalk"):
        fig, ax = plt.subplots(figsize=(3, 3))
        points = ax.scatter([0.2, 0.8], [0.2, 0.8])
        texts = label_points(ax, points, ["alpha", "beta"])
    assert all(t.get_bbox_patch() for t in texts)
    plt.close(fig)


def test_label_points_leaves_labels_bare_without_bbox():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.2, 0.8], [0.2, 0.8])
    texts = label_points(ax, points, ["alpha", "beta"], bbox=None)
    assert all(t.get_bbox_patch() is None for t in texts)
    plt.close(fig)


def test_label_points_outlines_boxes_like_their_leader_lines():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.5, 0.5, 0.51], [0.5, 0.51, 0.5])
    despine(ax)
    texts = label_points(ax, points, ["alpha", "beta", "gamma"])
    arrows = ax.patches
    assert arrows
    edge = to_rgba(plt.rcParams["axes.edgecolor"])
    for artist in [*arrows, *(t.get_bbox_patch() for t in texts)]:
        assert np.allclose(artist.get_edgecolor(), edge)
        assert artist.get_linewidth() == arrows[0].get_linewidth()
    plt.close(fig)


def test_label_points_leader_lines_touch_their_boxes():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.5, 0.5, 0.51], [0.5, 0.51, 0.5])
    despine(ax)
    label_points(ax, points, ["alpha", "beta", "gamma"])
    fig.canvas.draw()
    arrows = ax.patches
    assert arrows
    for arrow in arrows:
        start = arrow.get_transform().transform_path(arrow.get_path()).vertices[0]
        box = arrow.patchA.get_bbox_patch().get_window_extent()
        assert box.padded(1).contains(*start)
        assert not box.padded(-1).contains(*start)
    plt.close(fig)


@pytest.mark.parametrize("theme", ["rose-pine", "lilaq"])
def test_label_points_keeps_labels_off_the_axes_edge(theme):
    # adjustText holds labels inside the axes but lets their boxes touch its edge.
    with pk.context(theme, rc={"font.family": "DejaVu Sans"}):
        fig, ax = plt.subplots(figsize=(3, 3))
        points = ax.scatter([0, 0, 1, 1, 0.5], [0, 1, 0, 1, 1])
        despine(ax)
        texts = label_points(ax, points, ["HepG2", "K562", "A549", "HeLa", "MCF-7"])
        fig.canvas.draw()
        pad = plt.rcParams["legend.borderaxespad"] * texts[0].get_fontsize()
        inner = ax.bbox.padded(-pad * fig.dpi / 72 + 0.5)
        for text in texts:
            box = text.get_bbox_patch().get_window_extent()
            assert inner.contains(box.x0, box.y0) and inner.contains(box.x1, box.y1)
    plt.close(fig)


def test_label_points_without_leader_draws_no_lines():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.5, 0.5, 0.51], [0.5, 0.51, 0.5])
    label_points(ax, points, ["alpha", "beta", "gamma"], leader=False)
    assert not ax.patches
    plt.close(fig)


def test_label_points_places_labels_at_fixed_offsets(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("adjust_text ran")

    monkeypatch.setattr("adjustText.adjust_text", fail)
    fig, ax = plt.subplots(figsize=(3, 3), dpi=200)
    x, y = [0.2, 0.5, 0.8], [0.2, 0.5, 0.8]
    offsets = [(6, 4), (-6, -4), (0, 0)]
    points = ax.scatter(x, y)
    texts = label_points(
        ax, points, ["a", "b", "c"], offsets=offsets, leader=False, bbox=None
    )
    fig.canvas.draw()
    for text, (px, py), (dx, dy) in zip(
        texts, ax.transData.transform(np.column_stack([x, y])), offsets
    ):
        box = text.get_window_extent()
        ax_, ay = px + dx * fig.dpi / 72, py + dy * fig.dpi / 72
        anchor_x = {"left": box.x0, "right": box.x1, "center": box.x0 + box.width / 2}
        anchor_y = {"bottom": box.y0, "top": box.y1, "center": box.y0 + box.height / 2}
        assert anchor_x[text.get_horizontalalignment()] == pytest.approx(ax_, abs=1)
        assert anchor_y[text.get_verticalalignment()] == pytest.approx(ay, abs=1)
    assert [(t.get_ha(), t.get_va()) for t in texts] == [
        ("left", "bottom"),
        ("right", "top"),
        ("center", "center"),
    ]
    plt.close(fig)


def test_label_points_offsets_take_alignment_from_kwargs():
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.5], [0.5])
    (text,) = label_points(
        ax, points, ["a"], offsets=[(6, 4)], horizontalalignment="center", va="top"
    )
    assert (text.get_ha(), text.get_va()) == ("center", "top")
    plt.close(fig)


@pytest.mark.parametrize("leader", [True, False])
def test_label_points_offsets_draw_leader_lines_on_request(leader):
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.5], [0.5])
    (text,) = label_points(ax, points, ["a"], offsets=[(10, 10)], leader=leader)
    assert (text.arrow_patch is not None) == leader
    plt.close(fig)


def test_label_points_offsets_skip_leader_stubs():
    # A label right beside its marker got a 1 pt line that read as a dash after it.
    fig, ax = plt.subplots(figsize=(3, 3))
    points = ax.scatter([0.2, 0.8], [0.5, 0.5], s=9)
    near, far = label_points(ax, points, ["24", "192"], offsets=[(4, 0), (8, 0)])
    assert near.arrow_patch is None and far.arrow_patch is not None
    plt.close(fig)


def test_save_figure_keeps_dotted_stems(tmp_path):
    fig = plt.figure()
    written = save_figure(fig, tmp_path / "a.curve.svg") + save_figure(
        fig, tmp_path / "b.curve"
    )
    assert [p.name for p in written] == [
        "a.curve.svg",
        "a.curve.png",
        "b.curve.svg",
        "b.curve.png",
    ]
    assert all(p.exists() for p in written)
    plt.close(fig)


def test_despine_keeps_empty_lines_out_of_the_layout():
    # A boxplot without outliers has an empty flier line. Its marker-padded extent sits at
    # the figure origin. Unclipped, it dragged constrained layout down to that corner.
    fig, ax = plt.subplots(figsize=(3, 3))
    parts = ax.boxplot([0.33, 0.35, 0.36, 0.41, 0.46])
    despine(ax, categorical_x=True)
    fig.canvas.draw()
    assert parts["fliers"][0].get_clip_on() is True
    assert all(line.get_clip_on() is False for line in parts["whiskers"])
    assert ax.get_tightbbox(fig.canvas.get_renderer()).y0 >= 0
    plt.close(fig)


def test_despine_hides_mirrored_ticks():
    with mpl.rc_context(
        {
            "xtick.top": True,
            "ytick.right": True,
            "xtick.minor.visible": True,
            "ytick.minor.visible": True,
        }
    ):
        fig, ax = plt.subplots()
    ax.plot([0.3, 9.2], [1.1, 7.7])
    despine(ax)
    fig.canvas.draw()
    ticks = [
        *ax.xaxis.get_major_ticks(),
        *ax.xaxis.get_minor_ticks(),
        *ax.yaxis.get_major_ticks(),
        *ax.yaxis.get_minor_ticks(),
    ]
    assert not any(t.tick2line.get_visible() for t in ticks)
    assert all(t.tick1line.get_visible() for t in ticks)
    plt.close(fig)


def test_despine_categorical_axis_drops_minor_ticks():
    with mpl.rc_context({"xtick.minor.visible": True}):
        fig, ax = plt.subplots()
    ax.bar(["a", "b", "c"], [3.2, 1.0, 7.5])
    despine(ax, categorical_x=True)
    fig.canvas.draw()
    ticks = [*ax.xaxis.get_major_ticks(), *ax.xaxis.get_minor_ticks()]
    assert all(t.tick1line.get_markersize() == 0 for t in ticks)
    plt.close(fig)


@pytest.mark.parametrize(
    ("draw", "categorical_x", "figsize"),
    [
        (lambda ax: ax.bar(["first", "second", "third"], [3.2, 1.0, 7.5]), True, None),
        (lambda ax: ax.plot([0.3, 9.2], [1.1, 7.7]), False, None),
        # Constrained layout widens this axes, so laying it out adds ticks.
        (lambda ax: ax.plot([0.3, 9.2], [1.1, 7.7]), False, (2, 2)),
    ],
    ids=["categorical", "continuous", "continuous-small"],
)
def test_despine_keeps_rotated_tick_labels(draw, categorical_x, figsize):
    # Moving a spine rebuilds its axis's ticks. Rotation set on the old labels went back
    # to horizontal, so long category names overlapped.
    images = []
    for rotate_first in (True, False):
        fig, ax = plt.subplots(figsize=figsize)
        draw(ax)
        if rotate_first:
            plt.setp(
                ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor"
            )
            despine(ax, categorical_x=categorical_x)
        else:
            despine(ax, categorical_x=categorical_x)
            # Ticks rebuilt on the moved spines show where kept ticks belong.
            ax.xaxis.reset_ticks()
            ax.yaxis.reset_ticks()
            plt.setp(
                ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor"
            )
        fig.canvas.draw()
        assert all(t.get_rotation() == 45 for t in ax.get_xticklabels())
        images.append(np.asarray(fig.canvas.buffer_rgba()).copy())
        plt.close(fig)
    assert np.array_equal(*images)


@pytest.mark.parametrize(
    ("axis", "drawn"), [("y", ["y"]), ("x", ["x"]), ("both", ["y", "x"])]
)
def test_zero_line_defaults(axis, drawn):
    fig, ax = plt.subplots()
    ax.plot([1, 2], [3, 4])
    lines = zero_line(ax, axis)
    assert len(lines) == len(drawn)
    for line, name in zip(lines, drawn):
        data, (lo, _) = (
            (line.get_ydata(), ax.get_ylim())
            if name == "y"
            else (line.get_xdata(), ax.get_xlim())
        )
        assert list(data) == [0, 0]
        assert lo <= 0
        assert line.get_color() == plt.rcParams["axes.edgecolor"]
        assert line.get_linewidth() == 2 * plt.rcParams["grid.linewidth"]
    plt.close(fig)


def test_zero_line_aliases_override():
    fig, ax = plt.subplots()
    (line,) = zero_line(ax, lw=3, c="r")
    assert line.get_linewidth() == 3
    assert line.get_color() == "r"
    plt.close(fig)


def test_zero_line_rejects_unknown_axis():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError, match="axis must be"):
        zero_line(ax, "z")
    plt.close(fig)


def _chalk_axes(**kwargs):
    fig, ax = plt.subplots(figsize=(4, 3), **kwargs)
    return fig, ax


def _fitted(ax, name):
    axis = ax.xaxis if name == "x" else ax.yaxis
    spine = ax.spines["bottom" if name == "x" else "left"]
    return axis, spine, sorted(ax.get_xlim() if name == "x" else ax.get_ylim())


def _limits_after(plot, **kwargs):
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        plot(ax)
        trim_spines(ax, **kwargs)
        x, y = _fitted(ax, "x")[2], _fitted(ax, "y")[2]
        bounds = ax.spines["bottom"].get_bounds(), ax.spines["left"].get_bounds()
    plt.close(fig)
    return x, y, bounds


def test_trim_spines_ends_the_axis_on_a_tick_within_15_percent_of_a_spacing():
    # The ticks here are 1 apart, so 0.1 is inside 15% of a spacing.
    for edge in (10.0, 10.1, 9.9):
        (_, high), _, (x_bounds, _) = _limits_after(
            lambda ax, edge=edge: ax.plot([3, edge], [0, 1])
        )
        assert x_bounds[1] == 10
        # The limit holds data that runs past the tick, so none of it is cut.
        assert high == max(10, edge)


def test_trim_spines_adds_a_tick_when_the_nearest_is_further_than_15_percent():
    # 0.6 past the tick at 10 is more than 15% of a spacing of 1.
    (_, high), _, (x_bounds, _) = _limits_after(lambda ax: ax.plot([3, 10.6], [0, 1]))
    assert x_bounds[1] > 10.6
    assert high == x_bounds[1]


def test_trim_spines_spaces_the_ticks_as_matplotlib_does():
    with pk.context("chalk"):
        fig, (plain, trimmed) = plt.subplots(1, 2, figsize=(8, 3))
        for ax in (plain, trimmed):
            ax.plot([0, 1], [12, 87])
        trim_spines(trimmed, offset=0)
        fig.canvas.draw()
        assert np.diff(trimmed.get_yticks())[0] == np.diff(plain.get_yticks())[0]
        assert trimmed.get_ylim() == (10, 90)
    plt.close(fig)


def test_trim_spines_ends_ticks_and_line_on_the_limits():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2, 3], [-2.9, 3.4, 0.2, 1.0])
        trim_spines(ax)
        axis, spine, (low, high) = _fitted(ax, "y")
        ticks = axis.get_majorticklocs()
        assert spine.get_bounds() == (min(ticks), max(ticks)) == (low, high)
    plt.close(fig)


def test_trim_spines_gives_data_that_falls_on_zero_room_past_it():
    # A line that starts at zero: the tick and the line stay at zero, the limit stands out.
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        trim_spines(ax, offset=0)
        for name in ("x", "y"):
            axis, spine, (low, _) = _fitted(ax, name)
            ticks = axis.get_majorticklocs()
            assert low == pytest.approx(-0.15 * (ticks[1] - ticks[0]))
            assert spine.get_bounds()[0] == 0
            assert 0 in ticks
    plt.close(fig)


def test_trim_spines_gives_a_bar_baseline_no_room_when_the_categories_have_no_line():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar(list("abc"), [3.2, 1.4, 4.8])
        trim_spines(ax, categorical_x=True)
        low, high = sorted(ax.get_ylim())
        assert low == 0
        assert ax.spines["left"].get_bounds()[0] == 0
        assert high > 4.8
    plt.close(fig)


def test_trim_spines_puts_filled_shapes_on_the_axis_line_even_with_the_category_line():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar(list("abc"), [3.2, 1.4, 4.8])
        trim_spines(ax, categorical_x=True, categorical_line=True)
        assert min(ax.get_ylim()) == 0
    plt.close(fig)


@pytest.mark.parametrize("histtype", ["bar", "stepfilled"])
def test_trim_spines_puts_a_histogram_on_the_x_axis(histtype):
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.hist(
            np.random.default_rng(0).normal(0, 1, 300),
            np.arange(-3, 3.5, 0.5),
            histtype=histtype,
        )
        trim_spines(ax)
        assert min(ax.get_ylim()) == 0
        assert ax.spines["left"].get_bounds()[0] == 0
    plt.close(fig)


def test_trim_spines_puts_negative_bars_and_horizontal_bars_on_the_axis():
    with pk.context("chalk"):
        fig, (down, side) = plt.subplots(1, 2, figsize=(7, 3))
        down.bar(list("abc"), [-3.2, -1.4, -4.8])
        side.barh(list("abc"), [3.2, 1.4, 4.8])
        trim_spines(down, categorical_x=True, categorical_line=True)
        trim_spines(side, categorical_y=True, categorical_line=True)
        assert max(down.get_ylim()) == 0
        assert min(side.get_xlim()) == 0
    plt.close(fig)


def test_trim_spines_puts_a_shared_axis_on_zero_whichever_axes_is_trimmed_first():
    for first in (0, 1):
        with pk.context("chalk"):
            fig, axes = plt.subplots(1, 2, sharey=True, figsize=(6, 3))
            axes[0].hist(np.random.default_rng(0).normal(0, 1, 300), bins=12)
            axes[1].plot([0, 1, 2], [0, 30, 60])
            trim_spines(axes[first])
            trim_spines(axes[1 - first])
            assert min(axes[0].get_ylim()) == 0
        plt.close(fig)


def test_trim_spines_gives_a_line_or_an_unfilled_histogram_room_past_zero():
    with pk.context("chalk"):
        fig, (outline, line) = plt.subplots(1, 2, figsize=(7, 3))
        outline.hist(
            np.random.default_rng(0).normal(0, 1, 300),
            np.arange(-3, 3.5, 0.5),
            histtype="step",
        )
        line.plot([0, 1, 2], [0, 1, 2])
        trim_spines(outline, offset=0)
        trim_spines(line, offset=0)
        for ax in (outline, line):
            ticks = ax.get_yticks()
            assert min(ax.get_ylim()) == pytest.approx(-0.15 * (ticks[1] - ticks[0]))
    plt.close(fig)


def test_trim_spines_gives_data_ending_on_zero_room_past_it():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [-3.0, -1.0, 0.0])
        trim_spines(ax)
        ticks = ax.get_yticks()
        low, high = sorted(ax.get_ylim())
        assert high == pytest.approx(0.15 * (ticks[1] - ticks[0]))
        assert ax.spines["left"].get_bounds()[1] == 0
        assert low <= -3.0
    plt.close(fig)


def test_trim_spines_gives_no_room_past_a_tick_that_only_nearly_holds_the_data():
    # y runs from 0.01: on the zero tick for the fit, but not exactly zero.
    _, (low, _), (_, y_bounds) = _limits_after(lambda ax: ax.plot([0, 1], [0.01, 3.0]))
    assert low == 0
    assert y_bounds[0] == 0


def test_trim_spines_gives_a_categorical_axis_no_line_and_no_tick_marks():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar(list("abcd"), [3, 1, 4, 2])
        fig.canvas.draw()
        before = ax.get_xlim()
        trim_spines(ax, categorical_x=True)
        fig.canvas.draw()
        assert ax.get_xlim() == before
        assert not ax.spines["bottom"].get_visible()
        assert ax.spines["left"].get_visible()
        tick = ax.xaxis.get_major_ticks()[0]
        assert tick.tick1line.get_markersize() == 0
        assert [t.get_text() for t in ax.get_xticklabels()] == list("abcd")
        # The value axis keeps its line and its round ticks.
        assert ax.yaxis.get_major_ticks()[0].tick1line.get_markersize() > 0
    plt.close(fig)


def test_trim_spines_does_the_same_for_a_categorical_y_axis_and_for_both():
    with pk.context("chalk"):
        fig, (bars, heat) = plt.subplots(1, 2, figsize=(6, 3))
        bars.barh(list("abc"), [3, 1, 4])
        heat.imshow(np.arange(12).reshape(3, 4))
        trim_spines(bars, categorical_y=True)
        trim_spines(heat, categorical_x=True, categorical_y=True)
        assert not bars.spines["left"].get_visible()
        assert min(bars.get_xlim()) == 0
        assert not heat.spines["bottom"].get_visible()
        assert not heat.spines["left"].get_visible()
        assert heat.xaxis.get_major_ticks()[0].tick1line.get_markersize() == 0
        assert heat.yaxis.get_major_ticks()[0].tick1line.get_markersize() == 0
    plt.close(fig)


def test_trim_spines_keeps_a_categorical_line_and_its_ticks_when_asked():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar(list("abcd"), [3, 1, 4, 2])
        trim_spines(ax, categorical_x=True, categorical_line=True)
        assert ax.spines["bottom"].get_visible()
        assert ax.spines["bottom"].get_bounds() is None
        assert ax.xaxis.get_major_ticks()[0].tick1line.get_markersize() > 0
    plt.close(fig)


def test_trim_spines_keeps_limits_set_by_hand():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1], [0, 1])
        ax.set_ylim(0.2, 0.8)
        trim_spines(ax)
        assert ax.get_ylim() == (0.2, 0.8)
        low, high = ax.spines["left"].get_bounds()
        assert 0.2 <= low and high <= 0.8
    plt.close(fig)


def test_trim_spines_fits_axes_that_share_limits_to_all_their_data():
    with pk.context("chalk"):
        fig, (left, right) = plt.subplots(1, 2, sharey=True, figsize=(5, 3))
        left.plot([0, 1], [0, 3])
        right.plot([0, 1], [-1, 7])
        trim_spines(left)
        trim_spines(right)
        assert left.get_ylim() == right.get_ylim()
        assert left.spines["left"].get_bounds() == right.spines["left"].get_bounds()
        low, high = sorted(left.get_ylim())
        assert low <= -1 and high >= 7
    plt.close(fig)


def test_trim_spines_on_a_log_axis_ends_on_the_decades_of_the_data():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([1, 10, 100, 1000], [1, 2, 3, 4])
        ax.set_xscale("log")
        trim_spines(ax)
        assert sorted(ax.get_xlim()) == pytest.approx([1, 1000])
    plt.close(fig)


def test_trim_spines_on_a_log_axis_starts_at_the_decade_below_a_base_at_zero():
    # Bars and histograms rise from 0, which a log axis cannot show.
    for plot in (
        lambda ax: ax.bar([1, 2, 3], [5, 50, 500]),
        lambda ax: ax.hist(np.repeat([1, 2, 3], [5, 50, 500]), bins=3),
    ):
        with pk.context("chalk"):
            fig, ax = _chalk_axes()
            plot(ax)
            ax.set_yscale("log")
            trim_spines(ax)
            assert sorted(ax.get_ylim()) == pytest.approx([1, 1000])
            assert ax.spines["left"].get_bounds() == pytest.approx((1, 1000))
            # The base at 0 is outside the limits, so the bars stay clipped.
            assert all(bar.get_clip_on() for bar in ax.patches)
        plt.close(fig)


def test_trim_spines_on_a_single_value_and_an_empty_axes():
    with pk.context("chalk"):
        fig, (one, empty) = plt.subplots(1, 2, figsize=(5, 3))
        one.scatter([1], [1])
        trim_spines(one)
        trim_spines(empty)
        for name in ("x", "y"):
            _, _, limits = _fitted(one, name)
            assert limits[0] < 1 < limits[1]
        assert empty.spines["bottom"].get_bounds() == (0, 1)
    plt.close(fig)


def test_trim_spines_leaves_an_axis_without_ticks_alone():
    for hide in (
        lambda axis: axis.set_ticks([]),
        lambda axis: axis.set_major_locator(NullLocator()),
    ):
        with pk.context("chalk"):
            fig, ax = _chalk_axes()
            ax.plot([0, 1, 2], [1, 3, 2])
            hide(ax.xaxis)
            before = ax.get_xlim()
            trim_spines(ax)
            assert ax.get_xlim() == before
            assert ax.spines["bottom"].get_bounds() is None
            assert not len(ax.get_xticks())
            # The axis that has ticks is still fitted.
            assert ax.spines["left"].get_bounds() == (1, 3)
        plt.close(fig)


def test_trim_spines_follows_an_inverted_axis_and_repeats_to_the_same_fit():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0.3, 9.7], [0.3, 9.7])
        ax.invert_yaxis()
        trim_spines(ax)
        limits = ax.get_ylim()
        assert limits[0] > limits[1]
        trim_spines(ax)
        assert ax.get_ylim() == limits
        low, high = ax.spines["left"].get_bounds()
        assert low < high
    plt.close(fig)


def test_trim_spines_keeps_an_axis_inverted_when_its_ticks_stop_short_of_the_data():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 12], [0, 12])
        ax.set_yticks([0, 5, 10])
        ax.invert_yaxis()
        before = ax.get_ylim()
        trim_spines(ax)
        assert ax.get_ylim() == before
        assert ax.yaxis.get_inverted()
    plt.close(fig)


def test_trim_spines_leaves_a_log_axis_alone_when_its_ticks_stop_short_of_the_data():
    # Widening a log view in search of a tick past the data overflows a float.
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.loglog([1e-3, 1e3], [1e-3, 1e3])
        ax.set_xticks([1e-2, 1, 1e2])
        before = ax.get_xlim()
        trim_spines(ax)
        assert ax.get_xlim() == before
        assert ax.spines["bottom"].get_bounds() is None
    plt.close(fig)


def test_trim_spines_on_a_date_axis():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        days = [
            dt.datetime(2026, 1, 1, tzinfo=dt.UTC) + dt.timedelta(days=i)
            for i in range(60)
        ]
        ax.plot(days, range(60))
        trim_spines(ax)
        low, high = sorted(ax.get_xlim())
        assert low <= mdates.date2num(days[0])
        assert high >= mdates.date2num(days[-1])
    plt.close(fig)


def test_trim_spines_rounds_every_tick_mark_including_ones_drawn_later():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1], [0, 1])
        trim_spines(ax)
        ax.set_xlim(-30, 40)
        fig.canvas.draw()
        for axis in (ax.xaxis, ax.yaxis):
            ticks = axis.get_major_ticks()
            assert ticks
            for tick in ticks:
                for line in (tick.tick1line, tick.tick2line):
                    assert line._marker.get_capstyle() == CapStyle.round
    plt.close(fig)


def test_colorbar_is_as_tall_as_the_image_and_has_no_outline():
    fig, ax = plt.subplots(figsize=(5, 4))
    image = ax.imshow(np.arange(48).reshape(6, 8))
    cbar = colorbar(image, ax)
    fig.canvas.draw()
    assert cbar.ax.get_window_extent().height == pytest.approx(
        ax.get_window_extent().height
    )
    assert not cbar.outline.get_visible()
    # The default colorbar is taller than a fixed-aspect image.
    other = plt.figure(figsize=(5, 4))
    other_ax = other.subplots()
    other_cbar = other.colorbar(
        other_ax.imshow(np.arange(48).reshape(6, 8)), ax=other_ax
    )
    other.canvas.draw()
    assert (
        other_cbar.ax.get_window_extent().height > other_ax.get_window_extent().height
    )
    plt.close(fig)
    plt.close(other)


def test_colorbar_has_no_grid_on_a_look_that_draws_one():
    with pk.context("chalk"):
        fig, ax = plt.subplots()
        cbar = colorbar(ax.imshow(np.arange(4).reshape(2, 2)), ax)
        fig.canvas.draw()
        lines = cbar.ax.get_xgridlines() + cbar.ax.get_ygridlines()
        assert lines
        assert not any(line.get_visible() for line in lines)
    plt.close(fig)


def test_colorbar_defaults_to_the_mappables_axes_and_takes_kwargs():
    fig, ax = plt.subplots()
    cbar = colorbar(ax.imshow(np.arange(4).reshape(2, 2)), label="count")
    assert cbar.ax.get_ylabel() == "count"
    plt.close(fig)


def test_colorbar_rounds_its_tick_marks():
    fig, ax = plt.subplots()
    cbar = colorbar(ax.imshow(np.arange(4).reshape(2, 2)), ax)
    fig.canvas.draw()
    ticks = cbar.ax.yaxis.get_major_ticks()
    assert ticks
    assert all(t.tick2line._marker.get_capstyle() == CapStyle.round for t in ticks)
    plt.close(fig)


def test_trim_spines_takes_the_outline_off_spans_and_bands_but_not_off_bars():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        bar = ax.bar([1], [1])[0]
        span = ax.axvspan(1.2, 1.8, alpha=0.3)
        marked = ax.axvspan(2.2, 2.8, alpha=0.3, edgecolor="red")
        band = ax.fill_between([0, 4], 0.5, 1.5, alpha=0.3)
        area = ax.stackplot([0, 4], [1, 2])[0]
        scatter = ax.scatter([2], [1])
        trim_spines(ax)
        assert to_hex(bar.get_edgecolor()) == "#4c4c4c"
        assert to_hex(scatter.get_edgecolor()[0]) == "#4c4c4c"
        assert span.get_edgecolor()[3] == 0
        assert len(band.get_edgecolor()) == 0 and len(area.get_edgecolor()) == 0
        # An edge color chosen by hand stays.
        assert to_hex(marked.get_edgecolor()) == "#ff0000"
    plt.close(fig)


@pytest.mark.parametrize("kind", ["imshow", "pcolormesh", "hist2d", "contourf"])
def test_trim_spines_puts_filled_pixels_and_regions_on_the_axis_line(kind):
    rng = np.random.default_rng(0)
    z = rng.random((8, 10))
    xs, ys = np.meshgrid(np.linspace(0, 9, 10), np.linspace(0, 7, 8))
    draw = {
        "imshow": lambda ax: ax.imshow(z, extent=(0, 10, 0, 8), aspect="auto"),
        "pcolormesh": lambda ax: ax.pcolormesh(xs, ys, z, shading="nearest"),
        "hist2d": lambda ax: ax.hist2d(
            rng.random(400) * 10, rng.random(400) * 8, bins=8
        ),
        "contourf": lambda ax: ax.contourf(xs, ys, z),
    }[kind]
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        draw(ax)
        trim_spines(ax)
        data_x = ax.dataLim.intervalx
        data_y = ax.dataLim.intervaly
        # Whatever the data's edge, none of the zero room is added where the shape starts at zero.
        for limits, (lo, _) in ((ax.get_xlim(), data_x), (ax.get_ylim(), data_y)):
            if np.isclose(lo, 0):
                assert min(limits) == 0
    plt.close(fig)


def test_trim_spines_still_gives_contour_lines_room_past_zero():
    z = np.random.default_rng(0).random((8, 10))
    xs, ys = np.meshgrid(np.linspace(0, 9, 10), np.linspace(0, 7, 8))
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.contour(xs, ys, z)
        trim_spines(ax, offset=0)
        assert min(ax.get_xlim()) < 0
    plt.close(fig)


def test_trim_spines_gives_a_twin_axes_a_line_and_tick_marks_on_the_right():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 0])
        twin = ax.twinx()
        twin.plot([0, 1, 2], [0, 100, 50])
        trim_spines(ax)
        trim_spines(twin)
        fig.canvas.draw()
        assert twin.spines["right"].get_visible()
        assert not twin.spines["left"].get_visible()
        low, high = twin.spines["right"].get_bounds()
        assert (low, high) == (min(twin.get_yticks()), max(twin.get_yticks()))
        tick = twin.yaxis.get_major_ticks()[0]
        assert tick.tick2line.get_visible() and tick.tick2line.get_markersize() > 0
        # The first axes keeps its own line on the left.
        assert ax.spines["left"].get_visible()
    plt.close(fig)


def _marker_gaps(ax, xs, ys, radius_pt):
    """Pixels between a marker's rendered edge and each side of the axes, and the pixels
    between ticks on each axis."""
    ax.figure.canvas.draw()
    box = ax.get_window_extent()
    px = ax.transData.transform(np.column_stack([xs, ys]))
    r = radius_pt * ax.figure.dpi / 72
    gaps = {
        "left": px[:, 0].min() - r - box.x0,
        "right": box.x1 - (px[:, 0].max() + r),
        "bottom": px[:, 1].min() - r - box.y0,
        "top": box.y1 - (px[:, 1].max() + r),
    }
    xt, yt = ax.get_xticks()[:2], ax.get_yticks()[:2]
    steps = {
        "x": abs(np.diff(ax.transData.transform(np.column_stack([xt, [0, 0]]))[:, 0]))[
            0
        ],
        "y": abs(np.diff(ax.transData.transform(np.column_stack([[0, 0], yt]))[:, 1]))[
            0
        ],
    }
    return gaps, steps


def test_trim_spines_extends_the_limits_past_every_marker_without_moving_the_ticks():
    xs, ys = [0.02, 0.5, 0.9, 0.27, 0.6], [0.0097, 0.5, 0.85, 0.93, 0.73]
    with pk.context("chalk"):
        fig, (marked, bare) = plt.subplots(1, 2, figsize=(8, 3))
        marked.scatter(xs, ys, s=36)
        bare.plot(xs, ys, linestyle="none")  # the same data, with no markers
        trim_spines(marked, offset=0)
        trim_spines(bare, offset=0)
        for name in ("get_xticks", "get_yticks"):
            assert list(getattr(marked, name)()) == list(getattr(bare, name)())
        for side in ("bottom", "left"):
            assert marked.spines[side].get_bounds() == bare.spines[side].get_bounds()
        gaps, steps = _marker_gaps(marked, xs, ys, 3)
        # 15% of a tick spacing between each marker's edge and the edge of the axes.
        assert gaps["left"] >= 0.15 * steps["x"] - 0.5
        assert gaps["bottom"] >= 0.15 * steps["y"] - 0.5
        assert gaps["right"] >= 0.15 * steps["x"] - 0.5
        assert gaps["top"] >= 0.15 * steps["y"] - 0.5
        # The point near zero sits at the line's end, with the axes past it.
        assert min(marked.get_ylim()) < 0 and marked.spines["left"].get_bounds()[0] == 0
    plt.close(fig)


def test_trim_spines_keeps_line_markers_and_big_markers_inside():
    with pk.context("chalk"):
        fig, (on_ticks, big) = plt.subplots(1, 2, figsize=(8, 3))
        xs = np.linspace(0, 10, 11)
        on_ticks.plot(xs, xs * 0.9, "o-", markersize=8)
        big.scatter([0, 1, 2], [0, 1, 0], s=400)
        trim_spines(on_ticks, offset=0)
        trim_spines(big, offset=0)
        for ax, x, y, radius in (
            (on_ticks, xs, xs * 0.9, 4.5),
            (big, [0, 1, 2], [0, 1, 0], 10),
        ):
            gaps, steps = _marker_gaps(ax, x, y, radius)
            assert min(gaps.values()) >= 0.15 * min(steps.values()) - 0.5
    plt.close(fig)


def test_trim_spines_ignores_marker_values_a_log_axis_cannot_show():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.scatter([0, 1, 10, 100], [1, 2, 3, 4])
        ax.set_xscale("log")
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            trim_spines(ax, offset=0)
        low, high = sorted(ax.get_xlim())
        assert ax.spines["bottom"].get_bounds() == pytest.approx((1, 100))
        assert 0.1 < low < 1 and 100 < high < 1000
    plt.close(fig)


def test_trim_spines_clears_shared_markers_whichever_axes_is_trimmed_first():
    limits = []
    for first in (0, 1):
        with pk.context("chalk"):
            fig, axes = plt.subplots(1, 2, sharey=True, figsize=(6, 3))
            axes[0].plot([0, 1], [2, 8])
            axes[1].scatter([0, 1], [2, 8])
            trim_spines(axes[first], offset=0)
            trim_spines(axes[1 - first], offset=0)
            limits.append(axes[0].get_ylim())
        plt.close(fig)
    assert limits[0] == pytest.approx(limits[1])
    assert limits[0][0] < 2 and limits[0][1] > 8


def test_trim_spines_gives_lines_without_markers_the_usual_fit():
    # No marker has a size, so the 15% rule of the end ticks alone applies.
    (_, high), _, (x_bounds, _) = _limits_after(lambda ax: ax.plot([3, 10.0], [0, 1]))
    assert x_bounds[1] == 10
    assert high == 10


def _offsets(ax):
    """Each spine's outward offset in points."""
    return {side: spine.get_position()[1] for side, spine in ax.spines.items()}


def test_trim_spines_stands_both_lines_off_the_plot_area_by_8_points():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.scatter([0, 1, 2], [0.5, 1, 2])
        trim_spines(ax)
        offsets = _offsets(ax)
    assert offsets["left"] == offsets["bottom"] == 8
    plt.close(fig)


def test_trim_spines_takes_the_offset_as_a_keyword_in_points():
    with pk.context("chalk"):
        _, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        trim_spines(ax, offset=3)
        assert _offsets(ax)["left"] == _offsets(ax)["bottom"] == 3
    with pk.context("chalk"):
        _, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        trim_spines(ax, offset=0)
        assert _offsets(ax)["left"] == _offsets(ax)["bottom"] == 0
    plt.close("all")


def test_trim_spines_moves_a_line_without_moving_its_ticks_off_it():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        trim_spines(ax)
        fig.canvas.draw()
        spine = ax.spines["left"]
        # Tick marks hang off the line, so they move with it: the first tick's mark sits
        # at the same distance from the axes as the line.
        tick = ax.yaxis.get_major_ticks()[0].tick1line
        mark = tick.get_transform().transform((0, 0))[0]
        axes_edge = ax.transAxes.transform((0, 0))[0]
        assert axes_edge - mark == pytest.approx(8 * fig.dpi / 72)
        assert spine.get_bounds() == (min(ax.get_yticks()), max(ax.get_yticks()))
    plt.close(fig)


def test_trim_spines_keeps_the_end_tick_as_the_limit_where_the_gap_clears_a_point():
    # Data on zero would otherwise get 15% of a spacing past it, to clear the line.
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.scatter([0, 1, 2], [0, 1, 2], s=36)
        trim_spines(ax)
        assert min(ax.get_xlim()) == 0 and min(ax.get_ylim()) == 0
    plt.close(fig)


def test_trim_spines_extends_the_limit_by_what_a_marker_reaches_past_the_gap():
    with pk.context("chalk"):
        fig, (small, big) = plt.subplots(1, 2, figsize=(8, 3))
        small.scatter([0, 1, 2], [0, 1, 2], s=36)  # radius 3 pt, inside the 8 pt gap
        big.scatter([0, 1, 2], [0, 1, 2], s=1000)  # radius 16 pt
        trim_spines(small)
        trim_spines(big)
        assert min(small.get_xlim()) == 0
        assert min(big.get_xlim()) < 0
        # The line's end tick stays where it was.
        assert big.spines["bottom"].get_bounds()[0] == 0
    plt.close(fig)


def test_trim_spines_keeps_the_far_ends_as_they_were():
    # No line stands at the high end, so a marker there still gets room past the tick.
    xs = [0, 1, 2, 3, 4]
    with pk.context("chalk"):
        fig, (marked, bare) = plt.subplots(1, 2, figsize=(8, 3))
        marked.scatter(xs, xs, s=100)
        bare.plot(xs, xs, linestyle="none")
        trim_spines(marked)
        trim_spines(bare)
        assert max(marked.get_xlim()) > max(bare.get_xlim())
    plt.close(fig)


def test_trim_spines_leaves_the_x_line_on_the_baseline_of_bars_and_histograms():
    rng = np.random.default_rng(0)
    with pk.context("chalk"):
        fig, (hist, bars, area) = plt.subplots(1, 3, figsize=(10, 3))
        hist.hist(rng.normal(5, 1, 200), bins=15)
        bars.bar([1, 2, 3], [3, 5, 2])
        area.fill_between([1, 2, 3], 0, [1, 3, 2])
        for ax in (hist, bars, area):
            trim_spines(ax)
            offsets = _offsets(ax)
            assert offsets["bottom"] == 0
            assert offsets["left"] == 8
    plt.close(fig)


def test_trim_spines_leaves_the_y_line_on_the_baseline_of_horizontal_bars():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.barh([1, 2, 3], [3, 5, 2])
        trim_spines(ax)
        offsets = _offsets(ax)
        assert offsets["left"] == 0
        assert offsets["bottom"] == 8
    plt.close(fig)


def test_trim_spines_offsets_both_lines_for_a_histogram_off_zero_or_negative_bars():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar([1, 2, 3], [-3, 5, 2])
        trim_spines(ax)
        # The bars reach below zero, so none rests on the bottom edge.
        assert _offsets(ax)["bottom"] == 8
    plt.close(fig)


def test_trim_spines_offsets_only_the_value_line_of_a_categorical_axis():
    with pk.context("chalk"):
        _, ax = _chalk_axes()
        ax.bar(list("abc"), [3, 5, 2])
        trim_spines(ax, categorical_x=True)
        assert not ax.spines["bottom"].get_visible()
        # The bars rest on y = 0, where the hidden x line would be; the y line still
        # stands off the first bar.
        assert _offsets(ax)["left"] == 8
    with pk.context("chalk"):
        _, ax = _chalk_axes()
        ax.boxplot([[1, 2, 3, 4], [2, 3, 4, 8]])
        trim_spines(ax, categorical_x=True)
        assert not ax.spines["bottom"].get_visible()
        assert _offsets(ax)["left"] == 8
    plt.close("all")


def test_trim_spines_offsets_a_kept_categorical_line_like_a_continuous_one():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.boxplot([[1, 2, 3, 4], [2, 3, 4, 8]])
        trim_spines(ax, categorical_x=True, categorical_line=True)
        assert ax.spines["bottom"].get_visible()
        assert _offsets(ax)["bottom"] == _offsets(ax)["left"] == 8
    plt.close(fig)


def test_trim_spines_gives_a_heatmap_no_lines_to_move():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.imshow(np.arange(12).reshape(3, 4))
        trim_spines(ax, categorical_x=True, categorical_y=True)
        assert _offsets(ax)["left"] == _offsets(ax)["bottom"] == 0
        assert not ax.spines["left"].get_visible()
        assert not ax.spines["bottom"].get_visible()
    plt.close(fig)


def test_trim_spines_stands_a_twin_axes_right_line_off_the_plot_area():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 0])
        twin = ax.twinx()
        twin.plot([0, 1, 2], [0, 100, 50])
        trim_spines(ax)
        trim_spines(twin)
        assert _offsets(twin)["right"] == 8
        assert _offsets(ax)["left"] == 8
    plt.close(fig)


def test_trim_spines_gives_zero_room_at_the_end_of_an_inverted_axis_with_no_line():
    # An inverted y axis draws its high values at the bottom, where the x line stands.
    # Zero is then at the top, with no line to clear.
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        ax.invert_yaxis()
        trim_spines(ax)
        low, high = sorted(ax.get_ylim())
        assert low < 0
        assert high == 2
    plt.close(fig)


def test_trim_spines_keeps_tick_label_rotation_when_it_moves_a_line():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        ax.tick_params(axis="x", labelrotation=45)
        trim_spines(ax)
        fig.canvas.draw()
        assert all(label.get_rotation() == 45 for label in ax.xaxis.get_ticklabels())
    plt.close(fig)


def test_trim_spines_leaves_limits_set_by_hand_and_still_offsets_the_lines():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        ax.set_xlim(0.5, 1.5)
        trim_spines(ax)
        assert ax.get_xlim() == (0.5, 1.5)
        assert _offsets(ax)["left"] == 8
    plt.close(fig)


def test_despine_still_offsets_by_10_points():
    with pk.context("plain"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2], [0, 1, 2])
        pk.despine(ax)
        assert _offsets(ax)["left"] == _offsets(ax)["bottom"] == 10
    plt.close(fig)


def _grid_ink(ax, fig, name, tick):
    """The rows (or columns) of grid color across a grid line, averaged along its length,
    over the part of the axes that holds no data. Full grid gray counts as one pixel."""
    fig.canvas.draw()
    image = np.asarray(fig.canvas.buffer_rgba(), float)[..., :3].mean(axis=2)
    box = ax.get_window_extent()
    height = image.shape[0]
    grid = np.mean(to_rgb(mpl.rcParams["grid.color"])) * 255
    x0, x1 = int(box.x0), int(box.x1)
    y0, y1 = height - int(box.y1), height - int(box.y0)
    if name == "y":
        row = height - round(ax.transData.transform((0, tick))[1])
        strip = image[row - 8 : row + 9, x0 + int(0.8 * (x1 - x0)) : x1 - 4]
        across = strip
    else:
        col = round(ax.transData.transform((tick, 0))[0])
        strip = image[y0 + 4 : y0 + int(0.2 * (y1 - y0)), col - 8 : col + 9]
        across = strip.T
    return ((255 - across) / (255 - grid)).sum(axis=0).mean()


def test_trim_spines_draws_the_grid_line_on_an_edge_tick_as_thick_as_the_others():
    with pk.context("chalk"):
        fig, ax = plt.subplots(figsize=(6, 3.6), dpi=200)
        # Data far from the right and top edges, so the strips measured hold grid lines only.
        ax.plot([0, 1, 2, 3, 4, 5], [-0.4, -0.3, -0.2, -0.1, 0, 0.1])
        ax.set_xlim(0, 10)
        ax.set_ylim(-0.4, 1.0)
        ax.set_xticks(np.arange(0, 11, 2))
        trim_spines(ax)
        for name, ticks in (("x", ax.get_xticks()), ("y", ax.get_yticks())):
            ink = [_grid_ink(ax, fig, name, tick) for tick in ticks]
            # The first and last tick are on the edges; the rest are inside.
            inside = np.median(ink[1:-1])
            assert ink[0] == pytest.approx(inside, rel=0.2), (name, ink)
            assert ink[-1] == pytest.approx(inside, rel=0.2), (name, ink)
    plt.close(fig)


@pytest.mark.parametrize("twin_of", ["twinx", "twiny"])
@pytest.mark.parametrize("twin_first", [False, True])
def test_trim_spines_keeps_the_line_two_twin_axes_share_in_one_place(
    twin_of, twin_first
):
    side = "bottom" if twin_of == "twinx" else "left"
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        if twin_of == "twinx":
            ax.bar(range(5), [3, 5, 2, 4, 1])
            twin = ax.twinx()
            twin.plot(range(5), [10, 30, 20, 50, 40], "o-")
        else:
            ax.barh(range(5), [3, 5, 2, 4, 1])
            twin = ax.twiny()
            twin.plot([10, 30, 20, 50, 40], range(5), "o-")
        for trimmed in (twin, ax) if twin_first else (ax, twin):
            trim_spines(trimmed)
        assert _offsets(ax)[side] == _offsets(twin)[side] == 0
        # The bars' line is on the plot area, so the twin's lowest marker needs room.
        limits = twin.get_ylim() if twin_of == "twinx" else twin.get_xlim()
        assert min(limits) < 10
    plt.close(fig)


@pytest.mark.parametrize("order", [(0, 1, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)])
def test_trim_spines_places_the_lines_of_shared_and_twin_axes_the_same_in_any_order(
    order,
):
    with pk.context("chalk"):
        fig, (first, second) = plt.subplots(1, 2, sharey=True, figsize=(8, 3))
        first.plot([0, 1, 2], [0, 4, 2], "o-")
        second.plot([0, 1, 2], [0, 3, 5], "o-")
        twin = second.twinx()
        twin.bar([0, 1, 2], [10, 30, 20])
        axes = (first, second, twin)
        for index in order:
            trim_spines(axes[index])
        assert [_offsets(ax)["bottom"] for ax in axes] == [0, 0, 0]
        assert min(first.get_ylim()) < 0
    plt.close(fig)


@pytest.mark.parametrize("cut", ["zoom", "log"])
def test_trim_spines_keeps_markers_whole_at_the_start_of_an_axis_when_clipping_stays_on(
    cut,
):
    xs, ys = [0, 0, 1, 2, 3], [3, 4, 5, 9, 1]
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        points = ax.scatter(xs, ys, s=60)
        if cut == "zoom":
            ax.set_ylim(2, 6)
        else:
            # The bar's base at 0 is off a log axis, so the limits cut data off.
            ax.bar([2], [5])
            ax.set_yscale("log")
        trim_spines(ax)
        assert points.get_clip_on()
        gaps, _ = _marker_gaps(ax, xs, ys, np.sqrt(60) / 2)
        assert gaps["left"] > 0
    plt.close(fig)


def test_trim_spines_keeps_the_start_tight_under_hand_set_limits_that_hold_the_data():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        points = ax.scatter([0, 1, 2, 3], [3, 4, 5, 9], s=60)
        ax.set_ylim(0, 10)
        trim_spines(ax)
        assert min(ax.get_xlim()) == 0
        assert not points.get_clip_on()
    plt.close(fig)


@pytest.mark.parametrize("zoomed_first", [False, True])
def test_trim_spines_starts_a_shared_axis_the_same_when_one_axes_cuts_data_off(
    zoomed_first,
):
    with pk.context("chalk"):
        fig, (whole, zoomed) = plt.subplots(2, 1, sharex=True, figsize=(4, 5))
        whole.scatter([0, 1, 2], [1, 2, 3], s=60)
        zoomed.scatter([0, 1, 2], [3, 5, 9], s=60)
        zoomed.set_ylim(2, 6)
        for ax in (zoomed, whole) if zoomed_first else (whole, zoomed):
            trim_spines(ax)
        gaps, _ = _marker_gaps(zoomed, [0, 1], [3, 5], np.sqrt(60) / 2)
        assert gaps["left"] > 0
    plt.close(fig)


@pytest.mark.parametrize("bars", ["bar", "barh"])
def test_trim_spines_leaves_the_line_under_bars_on_a_log_axis(bars):
    base, value = ("bottom", "left") if bars == "bar" else ("left", "bottom")
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        getattr(ax, bars)([1, 2, 3, 4], [3, 10, 100, 1000])
        (ax.set_yscale if bars == "bar" else ax.set_xscale)("log")
        trim_spines(ax)
        # The bars run off the scale, so they reach the edge of the axes.
        assert _offsets(ax)[base] == 0
        assert _offsets(ax)[value] == 8
    plt.close(fig)


def test_trim_spines_offsets_both_lines_of_a_log_scatter():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.scatter([1, 2, 3], [1, 10, 100])
        ax.set_yscale("log")
        trim_spines(ax)
        assert _offsets(ax)["bottom"] == _offsets(ax)["left"] == 8
    plt.close(fig)


def test_trim_spines_leaves_the_line_under_bars_that_hang_from_zero_on_an_inverted_axis():
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.bar([1, 2, 3], [-3, -5, -2])
        ax.invert_yaxis()
        trim_spines(ax)
        assert _offsets(ax)["bottom"] == 0
        assert _offsets(ax)["left"] == 8
    plt.close(fig)


def test_trim_spines_rests_a_bar_on_a_line_only_by_its_base():
    with pk.context("chalk"):
        fig, (hist, bars) = plt.subplots(1, 2, figsize=(8, 3))
        # The first bin's side is at x = 0, and the first bar's side at y = 0.
        hist.hist(
            np.random.default_rng(0).beta(1.2, 4, 300), bins=np.linspace(0, 1, 21)
        )
        bars.barh([0.4, 1.4, 2.4], [3, 5, 2], height=0.8)
        trim_spines(hist)
        trim_spines(bars)
        assert (_offsets(hist)["bottom"], _offsets(hist)["left"]) == (0, 8)
        assert (_offsets(bars)["left"], _offsets(bars)["bottom"]) == (0, 8)
    plt.close(fig)


@pytest.mark.parametrize("margin", [None, 0])
def test_trim_spines_offsets_both_lines_under_a_span(margin):
    with pk.context("chalk"):
        fig, ax = _chalk_axes()
        ax.plot([0, 1, 2, 3], [0, 5, 3, 4], "o-")
        ax.axhspan(0, 1, alpha=0.2)
        if margin is not None:
            # Without margins the span's extent, read off the view, starts at x = 0.
            ax.margins(x=margin)
        trim_spines(ax)
        assert _offsets(ax)["bottom"] == _offsets(ax)["left"] == 8
    plt.close(fig)
