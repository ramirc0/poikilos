"""Figure helpers: spine trimming, point labels, zero lines and multi-format export."""

from pathlib import Path

import matplotlib as mpl
import numpy as np
from matplotlib import cbook
from matplotlib.collections import PathCollection, PolyCollection, QuadMesh
from matplotlib.colors import to_hex, to_rgba
from matplotlib.contour import ContourSet
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.markers import CapStyle, MarkerStyle
from matplotlib.text import Text
from matplotlib.transforms import Bbox


def _move_spines(ax, moved, offset):
    """Move each ``(axis, side)``'s spine outward by ``offset`` points, keeping its tick styling."""
    # Moving a spine rebuilds its axis's ticks, dropping label styling such as rotation.
    # A tick's parts depend on the spine only through their transforms.
    kept = [(axis, axis.majorTicks, axis.minorTicks) for axis, _ in moved]
    for _, side in moved:
        ax.spines[side].set_position(("outward", offset))
    for axis, major, minor in kept:
        for old, rebuilt in ((major, axis.majorTicks[0]), (minor, axis.minorTicks[0])):
            for tick in old:
                for part, new in zip(tick.get_children(), rebuilt.get_children()):
                    part.set_transform(new.get_transform())
        axis.majorTicks, axis.minorTicks = major, minor


def despine(ax, categorical_x=False, categorical_y=False, offset=10):
    """Offset the continuous axes' spines and trim them to the end ticks.

    Each continuous axis is fitted to its data without margins, then widened
    to the nearest ticks enclosing the data, so the trimmed spine never ends
    short of the data. When the locator has no enclosing tick (e.g. dates),
    the data edge becomes the end tick. A categorical axis has no spine, no
    offset and no tick marks, major or minor; its labels carry the categories
    and sit by the data. Top and right tick marks are hidden with their
    spines.

    When the limits hold all the data, the plotted artists are unclipped so
    markers and lines at the limits draw whole into the spine offset. Lines
    without data stay clipped. Limits that cut data off keep clipping on, such
    as a zoom or a log axis with values at or below 0 (e.g. a bar's base).

    Call after everything on the figure is drawn, titles and legends included.
    The figure is laid out first, so the ticks fit the axes size after layout.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to style.
    categorical_x : bool, default False
        Hide the bottom spine and x tick marks (bar charts, heatmaps).
    categorical_y : bool, default False
        Hide the left spine and y tick marks (horizontal bars, heatmaps).
    offset : float, default 10
        Distance in points between the data area and each continuous axis's
        spine.
    """
    ax.margins(0)
    ax.autoscale_view()
    ax.spines[["top", "right"]].set_visible(False)
    moved = [
        (axis, side)
        for axis, side, categorical in [
            (ax.xaxis, "bottom", categorical_x),
            (ax.yaxis, "left", categorical_y),
        ]
        if not categorical
    ]
    _move_spines(ax, moved, offset)
    ax.tick_params(which="both", top=False, right=False)
    # The locator scales its tick count with the axes size, which layout can change a lot.
    ax.get_figure(root=True).draw_without_rendering()
    for axis, set_lim, spine, categorical in [
        (ax.yaxis, ax.set_ylim, ax.spines["left"], categorical_y),
        (ax.xaxis, ax.set_xlim, ax.spines["bottom"], categorical_x),
    ]:
        spine.set_visible(not categorical)
        if categorical:
            axis.set_tick_params(which="both", length=0)
            # Autoscaling, a twin would refit the shared axis with its own margins.
            set_lim(axis.get_view_interval())
            continue
        lo, hi = sorted(axis.get_view_interval())
        # Calling the locator reads the view limits itself; date locators reject raw floats.
        ticks = axis.get_major_locator()()
        lo = max((t for t in ticks if t <= lo), default=lo)
        hi = min((t for t in ticks if t >= hi), default=hi)
        axis.set_ticks(sorted({lo, hi, *(t for t in ticks if lo <= t <= hi)}))
        # Ticks added by layout or set_ticks copy the first tick's label styling,
        # except rotation_mode.
        first, *rest = axis.majorTicks
        for tick in rest:
            tick.label1.set_rotation_mode(first.label1.get_rotation_mode())
            tick.label2.set_rotation_mode(first.label2.get_rotation_mode())
        # Python 3.11 reads reverse= through __index__, which numpy >= 2.3 rejects on np.bool_.
        set_lim(sorted((lo, hi), reverse=bool(axis.get_inverted())))
        spine.set_bounds(lo, hi)
    _unclip(ax)


def _unclip_grid(ax):
    """Draw the grid lines at the edges of the axes whole.

    The limits are the end ticks, so a grid line there sits on the edge of the axes, and
    the axes clip its outer half. Unclipped, it is as thick as the others.
    """
    for axis in (ax.xaxis, ax.yaxis):
        for tick in [*axis.get_major_ticks(), *axis.get_minor_ticks()]:
            tick.gridline.set_clip_on(False)


def _holds_data(ax):
    """Whether the limits hold all the data. A direction without data counts as held."""
    low, high = np.sort(ax.viewLim.get_points(), axis=0)
    data = ax.dataLim.get_points()
    return bool(np.all((low <= data) & (data <= high) | ~np.isfinite(data)))


def _unclip(ax):
    """Draw the plotted artists whole where they meet the limits, if the limits hold all the data."""
    # Unclipped, data outside the limits would draw. A log axis leaves values <= 0
    # outside, such as a bar's base at 0.
    if _holds_data(ax):
        # An empty line's marker-padded extent sits at the figure origin. Unclipped,
        # it drags constrained layout there (e.g. boxplot fliers with no outliers).
        lines = [line for line in ax.lines if len(line.get_xydata())]
        for artist in [*lines, *ax.collections, *ax.patches]:
            artist.set_clip_on(False)


# How close an end tick may be to the data's edge before no tick past it is needed, and how
# far a zero baseline's limit stands out, as a fraction of the spacing between ticks.
_NEAR = 0.15
# The space the limits leave between a marker's rendered edge and the edge of the axes, as a
# fraction of the spacing between ticks. The end ticks do not move for it.
_CLEAR = 0.15
# Distance in points from a categorical axis to its labels once the line and ticks are gone.
_CATEGORY_PAD = 6


def _data_interval(ax, name):
    """The data's extent along ``name`` over ``ax`` and the axes that share its limits."""
    group = ax.get_shared_x_axes() if name == "x" else ax.get_shared_y_axes()
    lows, highs = [], []
    for other in group.get_siblings(ax):
        low, high = other.dataLim.intervalx if name == "x" else other.dataLim.intervaly
        if np.isfinite(low) and np.isfinite(high):
            # A log axis cannot show values <= 0, such as a bar's base at 0.
            axis = other.xaxis if name == "x" else other.yaxis
            low, high = axis.limit_range_for_scale(low, high)
            lows.append(low)
            highs.append(high)
    return (min(lows), max(highs)) if lows else None


def _is_span(ax, patch):
    """Whether ``patch`` is a span highlight (``axvspan``, ``axhspan``), not a shape in the data."""
    # A span draws in a blend of axes and data coordinates; bars, histograms and other
    # shapes in data coordinates.
    return patch.get_data_transform() is not ax.transData


def _filled_interval(ax, name, bases=False):
    """The extent along ``name`` of the filled shapes: bars, histograms, areas, images.

    Like :func:`_data_interval`, it covers ``ax`` and the axes that share its limits.
    With ``bases``, a bar counts only along the axis its base is measured on, so its side
    is left out.
    """
    group = ax.get_shared_x_axes() if name == "x" else ax.get_shared_y_axes()
    sideways = "vertical" if name == "x" else "horizontal"
    lows, highs = [], []
    for other in group.get_siblings(ax):
        to_data = other.transData.inverted()
        on_their_side = {
            patch
            for bars in other.containers
            if bases and getattr(bars, "orientation", None) == sideways
            for patch in bars
        }
        for patch in other.patches:
            # A span's extent, read off the display, is the view itself along one axis.
            if (
                patch.get_fill()
                and not _is_span(other, patch)
                and patch not in on_their_side
            ):
                box = to_data.transform_bbox(patch.get_extents())
                lows.append(box.xmin if name == "x" else box.ymin)
                highs.append(box.xmax if name == "x" else box.ymax)
        for collection in other.collections:
            filled = isinstance(collection, PolyCollection | QuadMesh) or (
                isinstance(collection, ContourSet) and collection.filled
            )
            if filled:
                box = collection.get_datalim(other.transData)
                lows.append(box.xmin if name == "x" else box.ymin)
                highs.append(box.xmax if name == "x" else box.ymax)
        for image in other.images:
            # imshow, and pcolormesh's cousins that draw pixels: the extent is the shape.
            left, right, bottom, top = image.get_extent()
            lows.append(min(left, right) if name == "x" else min(bottom, top))
            highs.append(max(left, right) if name == "x" else max(bottom, top))
    finite = [
        (lo, hi) for lo, hi in zip(lows, highs) if np.isfinite(lo) and np.isfinite(hi)
    ]
    if not finite:
        return None
    return min(lo for lo, _ in finite), max(hi for _, hi in finite)


def _point_extents(ax, name):
    """Each point artist's extent along ``name`` and its rendered radius in points.

    Like :func:`_data_interval`, it covers ``ax`` and the axes that share its limits.
    """
    index = 0 if name == "x" else 1
    group = ax.get_shared_x_axes() if name == "x" else ax.get_shared_y_axes()
    out = []
    for other in group.get_siblings(ax):
        # A log axis cannot show values <= 0, so they have no marker to clear.
        within = (other.xaxis if name == "x" else other.yaxis).limit_range_for_scale
        for line in other.lines:
            if (
                line.get_marker() in (None, "None", "", " ")
                or line.get_markersize() <= 0
            ):
                continue
            values = np.asarray(line.get_xydata(), float)[:, index]
            values = values[np.isfinite(values)]
            if values.size:
                radius = (line.get_markersize() + line.get_markeredgewidth()) / 2
                out.append((*within(values.min(), values.max()), radius))
        for collection in other.collections:
            if not isinstance(collection, PathCollection):
                continue
            offsets = np.ma.filled(
                np.ma.asarray(collection.get_offsets(), float), np.nan
            )
            values = offsets[:, index] if offsets.size else np.array([])
            values = values[np.isfinite(values)]
            if values.size:
                sizes = np.asarray(collection.get_sizes(), float)
                area = (
                    sizes.max() if sizes.size else mpl.rcParams["lines.markersize"] ** 2
                )
                widths = np.asarray(collection.get_linewidths(), float)
                radius = np.sqrt(area) / 2 + (widths.max() if widths.size else 0) / 2
                out.append((*within(values.min(), values.max()), radius))
    return out


def _fit_axis(ax, name, categorical, zero_room=True, line=False, gap=0.0):
    """Fit one axis's limits, ticks and line to the data. See :func:`trim_spines`.

    ``gap`` is how far in points the other axis's line stands off the edge where this
    axis starts, 0 when it sits on the edge. A gap is room enough: the limit at that end
    is the end tick, and a marker only needs room for what reaches past the gap.
    """
    axis = ax.xaxis if name == "x" else ax.yaxis
    # A twin axes puts its value axis on the right (or the top); the look draws no spine
    # there, and the twin's own left line would only repeat the first axes'.
    far = axis.get_ticks_position() == ("top" if name == "x" else "right")
    near_side, far_side = ("bottom", "top") if name == "x" else ("left", "right")
    side = far_side if far else near_side
    set_lim = ax.set_xlim if name == "x" else ax.set_ylim
    spine = ax.spines[side]
    if far and not categorical:
        spine.set_visible(True)
        ax.spines[near_side].set_visible(False)
        ax.tick_params(axis=name, **{far_side: True, near_side: False})
    if categorical:
        if not line:
            # The labels carry the categories: no line, and no tick marks to hang off it.
            spine.set_visible(False)
            ax.tick_params(axis=name, length=0, pad=_CATEGORY_PAD)
        return
    view = np.array(sorted(axis.get_view_interval()), float)
    extent = _data_interval(ax, name)
    manual = not getattr(ax, f"get_autoscale{name}_on")()
    if extent is None or manual:
        # Limits set by hand, such as a zoom, stand. So does an axes with nothing drawn.
        # The line still ends on the first and last tick in view.
        ticks = np.asarray(axis.get_majorticklocs(), float)
        slack = 1e-9 * np.ptp(view)
        inside = ticks[(ticks >= view[0] - slack) & (ticks <= view[1] + slack)]
        if inside.size:
            spine.set_bounds(inside.min(), inside.max())
        return
    low, high = extent
    inverted = bool(axis.get_inverted())
    # The other axis's line is at the axes' left or bottom edge, which an inverted axis
    # draws its high values on.
    tight_low, tight_high = bool(gap) and not inverted, bool(gap) and inverted
    transform = axis.get_transform()
    s_low, s_high = np.ravel(transform.transform([low, high]))
    span = s_high - s_low

    def pick(ticks, s_ticks, step, edge, upper):
        """The end tick for a data edge: the nearest if within reach, else one beyond."""
        slack = 1e-9 * max(np.ptp(s_ticks), 1e-300)
        nearest = np.argmin(np.abs(s_ticks - edge))
        if abs(s_ticks[nearest] - edge) <= _NEAR * step + slack:
            return ticks[nearest]
        beyond = ticks[(s_ticks > edge + slack) if upper else (s_ticks < edge - slack)]
        return (beyond.min() if upper else beyond.max()) if beyond.size else None

    # Points have a size: the ends must stand clear of every rendered marker.
    length = (ax.bbox.width if name == "x" else ax.bbox.height) * 72 / ax.figure.dpi
    points = [
        (*np.ravel(transform.transform([lo, hi])), radius)
        for lo, hi, radius in _point_extents(ax, name)
    ]

    def settle(ticks, s_ticks, step):
        """The end ticks for the data, or None if the ticks run out."""
        slack = 1e-9 * max(np.ptp(s_ticks), 1e-300)
        first = pick(ticks, s_ticks, step, s_low, False)
        last = pick(ticks, s_ticks, step, s_high, True)
        if first is None or last is None:
            return None, None
        if first >= last:
            # Both ends reached the same tick: take the ticks strictly beyond instead.
            first = ticks[s_ticks < s_low - slack].max(initial=ticks.min())
            last = ticks[s_ticks > s_high + slack].min(initial=ticks.max())
        return first, last

    # A single value has no extent to widen by, so widen by its own size, or a decade.
    widen = 0.5 * span or 0.5 * max(abs(s_low), 1.0)
    # The locator spaces its ticks for the view it is asked about, and a wider view gets
    # coarser ticks. Ask about the data's own extent first. Widen only while no tick
    # lies beyond the data, as on a date axis.
    pad = 0.0 if span else widen
    first = last = None
    for _ in range(8):
        with np.errstate(over="ignore"):
            wide = np.ravel(transform.inverted().transform([s_low - pad, s_high + pad]))
        if not np.isfinite(wide).all():
            # A log view widened past what a float holds: no tick lies beyond the data.
            break
        set_lim(*sorted(wide), auto=None)
        ticks = np.asarray(axis.get_major_locator()(), float)
        ticks = np.unique(ticks[np.isfinite(ticks)])
        if not ticks.size:
            # Nothing to end the line on, such as after set_ticks([]).
            break
        s_ticks = np.ravel(transform.transform(ticks))
        step = np.median(np.diff(s_ticks)) if s_ticks.size > 1 else 1.0
        first, last = settle(ticks, s_ticks, step)
        if first is not None and last is not None:
            break
        pad = max(2 * pad, widen)
    set_lim(*view[::-1] if inverted else view, auto=None)
    if first is None or last is None:
        return
    # The limits hold all the data, so data past an end tick by up to 15% of a tick spacing is drawn, not cut.
    limits = [min(first, low), max(last, high)]
    if zero_room and axis.get_scale() == "linear":
        # Data that falls exactly on zero, at the end of the axis, gets some room past it,
        # unless a filled shape rests on it: a bar or a histogram sits on the axis line.
        atol = 1e-9 * step
        filled = _filled_interval(ax, name)
        rests_low = filled is not None and np.isclose(filled[0], 0, atol=atol)
        rests_high = filled is not None and np.isclose(filled[1], 0, atol=atol)
        if (
            np.isclose(low, 0, atol=atol)
            and np.isclose(first, 0, atol=atol)
            and not rests_low
            and not tight_low
        ):
            limits[0] = -_NEAR * step
        if (
            np.isclose(high, 0, atol=atol)
            and np.isclose(last, 0, atol=atol)
            and not rests_high
            and not tight_high
        ):
            limits[1] = _NEAR * step
    if points:
        # A marker has a size: the limits stand clear of its rendered edge, past the end tick
        # if need be. The radius is a share of the axis, which grows with the limits.
        lo, hi = np.ravel(transform.transform(limits))
        for _ in range(4):
            size = hi - lo
            for p_low, p_high, radius in points:
                clear = radius / length * size + _CLEAR * step
                # Past the line's gap only what the marker reaches beyond it.
                reach = max(radius - gap, 0) / length * size
                clear_low = reach if tight_low else clear
                clear_high = reach if tight_high else clear
                lo, hi = min(lo, p_low - clear_low), max(hi, p_high + clear_high)
        limits = list(np.ravel(transform.inverted().transform([lo, hi])))
    slack = 1e-9 * max(np.ptp(ticks), 1e-300)
    chosen = ticks[(ticks >= first - slack) & (ticks <= last + slack)]
    axis.set_ticks(chosen)
    set_lim(*limits[::-1] if inverted else limits)
    spine.set_bounds(chosen.min(), chosen.max())


def _line_side(ax, axis):
    """The side of the axes whose spine is ``axis``'s line: the far side on a twin axes."""
    if axis is ax.xaxis:
        return "top" if axis.get_ticks_position() == "top" else "bottom"
    return "right" if axis.get_ticks_position() == "right" else "left"


def _tied(ax, name):
    """``ax``, the axes that share its limits along ``name``, their twins, and so on.

    A twin draws the line of the axis it shares over the first axes' own, and axes that
    share limits are fitted against each other's lines. One answer has to cover them all.
    """
    tied, todo = [], [ax]
    while todo:
        other = todo.pop()
        if other not in tied:
            tied.append(other)
            shared = (
                other.get_shared_x_axes() if name == "x" else other.get_shared_y_axes()
            )
            # matplotlib 3.11 has no public way to list an axes' twins.
            todo += [
                *shared.get_siblings(other),
                *other._twinned_axes.get_siblings(other),
            ]
    return tied


def _rests_on_zero(ax, name):
    """Whether a filled shape rests on zero where axis ``name`` starts.

    That is the edge of the axes where the other axis's line is. Bars, histograms and
    areas sit on a line at zero.
    """
    axis = ax.xaxis if name == "x" else ax.yaxis
    filled, extent = _filled_interval(ax, name, bases=True), _data_interval(ax, name)
    if filled is None or extent is None:
        return False
    end = 1 if axis.get_inverted() else 0
    atol = 1e-9 * max(extent[1] - extent[0], 1.0)
    # A log axis cannot show zero: a shape based there runs off the start of the scale.
    zero = np.clip(0, *extent)
    return bool(
        np.isclose(filled[end], 0, atol=atol)
        and np.isclose(extent[end], zero, atol=atol)
    )


def _unoutline(ax):
    """Take the theme's outline off span highlights and filled bands, which it also reaches."""
    if not mpl.rcParams["patch.force_edgecolor"]:
        return
    outline = to_hex(mpl.rcParams["patch.edgecolor"])
    for patch in ax.patches:
        if _is_span(ax, patch) and to_hex(patch.get_edgecolor()) == outline:
            patch.set_edgecolor("none")
    for collection in ax.collections:
        # fill_between and stackplot: a band is a highlight, not a shape to outline.
        if isinstance(collection, PolyCollection) and not isinstance(
            collection, QuadMesh
        ):
            edges = collection.get_edgecolor()
            if len(edges) and all(to_hex(edge) == outline for edge in edges):
                collection.set_edgecolor("none")


def _round_ticks(*axes):
    """Give the tick marks round ends. The end on the axis line sits under the line."""
    for ax in axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tick in [*axis.get_major_ticks(), *axis.get_minor_ticks()]:
                for line in (tick.tick1line, tick.tick2line):
                    line.set_marker(
                        MarkerStyle(line.get_marker(), capstyle=CapStyle.round)
                    )


def trim_spines(
    ax, categorical_x=False, categorical_y=False, *, categorical_line=False, offset=8
):
    """Fit each continuous axis to its data: end ticks near it, a line to match.

    For looks that draw a bottom and a left axis line, such as ``chalk``. The limits
    are the first and last tick, widened to hold all the data, the axis line runs between
    the ticks, and the tick marks get round ends. An end tick is the tick nearest the data's edge when that is within
    15% of the spacing between ticks, whichever side of the edge it is on. Otherwise it is the
    first tick beyond the edge, so the line does not end under a bar, a marker or a line.

    **Zero gets room, unless a shape rests on it.** A line or a point that falls exactly on
    zero at the end of an axis keeps its tick at zero and stands the limit out 15% of a
    tick spacing past it. A filled shape that rests on zero, such as a bar, a histogram
    an area or an image (``imshow``, ``pcolormesh``, ``contourf``), sits on the axis line instead: its baseline is at zero, the limit is zero.

    **Points are drawn whole.** A marker has a size, so the limits extend past every rendered
    marker, scatter point or line marker, until its edge, not its center, is 15% of a tick
    spacing from the edge of the axes, in both directions. The ticks and the axis line stay
    where they would be without the markers: a point on zero or on a tick sits on the
    line's end, and the axes extend beyond it.

    **A categorical axis has no line.** With ``categorical_x=True`` the bottom axis loses
    its line and its tick marks and keeps its labels, 6 pt from the axes; the left axis
    does the same with ``categorical_y=True``, and a heatmap passes both. The value axis
    beside it then has no line to stand clear of, so data on zero sits on the edge of the
    axes with no room past it. The limits are left as they are. ``categorical_line=True``
    keeps the full-width line and the tick marks.

    An axis whose limits were set by hand (``ax.set_ylim``), such as a zoom, keeps them;
    its line ends on the first and last tick in view. Axes that share limits are fitted
    to the data of all of them. The figure is laid out first, so the ticks fit the axes
    size after layout; the ticks are then fixed. The limits hold all the data, so data
    that runs past an end tick by up to 15% of a tick spacing is drawn in full, and
    artists that meet the limits are unclipped.

    It also takes the theme's outline (see ``outlines`` in :func:`poikilos.use`) off span
    highlights and filled bands, which the outline reaches but should not outline.

    **The lines stand off the plot area.** Each axis line moves outward by ``offset``
    points, so the lines do not meet at a corner and the grid ends at the end ticks. The
    gap clears the points at the start of the axis, so the limit there is the end tick
    itself, with no room added for zero or for a marker that fits in the gap. A line stays
    on the plot area where a filled shape rests on zero at the other axis: the x line of a
    bar chart or a histogram sits at y = 0, and a horizontal bar chart's y line at x = 0.
    The other line is offset all the same. A bar rests on a line by its base, not its side,
    and a span highlight rests on none. Bars on a log axis run off the scale and count as
    resting. Axes that share limits, and their twins, get one placement. Where the limits
    cut data off, such as a zoom or a log axis with values at or below zero, clipping
    stays on, so the start keeps the room it has without an offset. ``offset=0`` keeps
    every line on the plot area.

    Call after everything on the figure is drawn, titles and legends included, because
    the fit reads the data and later artists are not counted.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to style.
    categorical_x : bool, default False
        The bottom axis holds categories: no line, no tick marks (bar charts, boxplots,
        heatmaps).
    categorical_y : bool, default False
        The left axis holds categories: no line, no tick marks (horizontal bars,
        heatmaps).
    categorical_line : bool, default False
        Keep a categorical axis's full-width line and tick marks.
    offset : float, default 8
        Distance in points between the plot area and each axis line that is not
        resting on a filled shape. 0 leaves the lines on the plot area.
    """
    # With no line on the other axis, a baseline on zero needs no room to stand clear of it.
    bare_x = categorical_x and not categorical_line
    bare_y = categorical_y and not categorical_line
    # A line stands off the plot area, unless a filled shape rests on zero at the other axis.
    tied = {name: _tied(ax, name) for name in "xy"}
    rests = {
        name: any(_rests_on_zero(other, name) for other in tied[name]) for name in "xy"
    }
    stand_x = bool(offset) and not bare_x and not rests["y"]
    stand_y = bool(offset) and not bare_y and not rests["x"]
    # Move the lines before the layout, which makes room for them, so the ticks fit the final size.
    _move_spines(
        ax,
        [
            (axis, _line_side(ax, axis))
            for axis, stand in ((ax.xaxis, stand_x), (ax.yaxis, stand_y))
            if stand
        ],
        offset,
    )
    ax.get_figure(root=True).draw_without_rendering()
    # A gap is room only for artists drawn into it, and _unclip leaves clipping on where
    # the limits cut data off. The fits never cut data, so this holds once they are done.
    whole = {name: all(map(_holds_data, tied[name])) for name in "xy"}
    _fit_axis(
        ax,
        "x",
        categorical_x,
        zero_room=not bare_y,
        line=categorical_line,
        gap=offset if stand_y and whole["x"] else 0.0,
    )
    _fit_axis(
        ax,
        "y",
        categorical_y,
        zero_room=not bare_x,
        line=categorical_line,
        gap=offset if stand_x and whole["y"] else 0.0,
    )
    _round_ticks(ax)
    _unoutline(ax)
    _unclip(ax)
    _unclip_grid(ax)


def colorbar(mappable, ax=None, *, width=0.045, pad=0.04, **kwargs):
    """Add a colorbar as tall as its axes, without an outline.

    ``fig.colorbar(im, ax=ax)`` is as tall as the box the layout gave the axes. An axes
    with a fixed aspect, such as the one ``imshow`` makes, draws smaller than that box,
    so the colorbar ends up taller than the image. This one sits in an inset beside the
    axes as it is drawn, so its height is the image's.

    Parameters
    ----------
    mappable : matplotlib.cm.ScalarMappable
        What the colorbar describes, e.g. the image ``ax.imshow`` returns.
    ax : matplotlib.axes.Axes, optional
        Axes the colorbar sits beside. Defaults to the mappable's own axes.
    width : float, default 0.045
        Width of the colorbar, as a fraction of the axes' width.
    pad : float, default 0.04
        Gap between the axes and the colorbar, as a fraction of the axes' width.
    **kwargs
        Passed to ``Figure.colorbar`` (e.g. ``label=``, ``ticks=``).

    Returns
    -------
    matplotlib.colorbar.Colorbar
    """
    ax = mappable.axes if ax is None else ax
    cax = ax.inset_axes([1 + pad, 0, width, 1])
    # A look's grid would show through a colormap that fades to transparent.
    cax.grid(False)
    cbar = ax.get_figure(root=True).colorbar(mappable, cax=cax, **kwargs)
    cbar.outline.set_visible(False)
    _round_ticks(cax)
    return cbar


def fit_legend(fig):
    """Grow ``fig`` so legends outside the axes stop shrinking them.

    Constrained layout keeps the figure size and takes the room a legend
    outside the axes needs from the axes, so a square plot turns into a
    rectangle. This grows the figure by that room instead, and the axes keep
    the size they have without the legends. The figure ends up larger than
    its ``figsize``. Legends inside the axes take no room, so a figure with
    only those keeps its size. Call after adding every legend, title and
    label, before :func:`despine` and :func:`label_points`.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        Figure laid out by constrained layout. Compressed layout fits the
        layout boxes to fixed-aspect axes, so the figure grows on both sides.
    """
    legends = [
        legend
        for legend in (ax.get_legend() for ax in fig.axes)
        if legend and legend.get_in_layout()
    ]

    def drawn_and_layout_sizes():
        fig.draw_without_rendering()
        drawn = [ax.bbox.size / fig.dpi for ax in fig.axes]
        layout = [
            ax.get_position(original=True).size * fig.get_size_inches()
            for ax in fig.axes
        ]
        return np.array(drawn), np.array(layout)

    # Constrained layout makes room for figure legends whatever their in_layout.
    fig_legends, fig.legends = fig.legends, []
    for legend in legends:
        legend.set_in_layout(False)
    target, _ = drawn_and_layout_sizes()
    fig.legends = fig_legends
    for legend in legends:
        legend.set_in_layout(True)
    # Axes in a row share each step's new room, so one step falls short.
    for _ in range(10):
        drawn, layout = drawn_and_layout_sizes()
        # A fixed aspect leaves an axes short of its layout box on one side.
        # More room on that side only adds blank space.
        missing = np.where(drawn < layout - 1e-3, 0, target - drawn).max(axis=0)
        if np.allclose(missing, 0, atol=1e-3):
            break
        fig.set_size_inches(fig.get_size_inches() + missing)


class _BoxedText(Text):
    """Text whose window extent includes its box, so adjustText keeps boxes apart."""

    def get_window_extent(self, renderer=None, dpi=None):
        extent = super().get_window_extent(renderer, dpi)
        box = self.get_bbox_patch()
        if box is None:
            return extent
        # Text places its box only when drawn.
        self.update_bbox_position_size(self._renderer)
        return Bbox.union([extent, box.get_window_extent()])


def label_points(ax, points, labels, offsets=None, leader=True, **kwargs):
    """Label scatter markers, moving the labels off each other and the markers.

    Each label sits in a box with the legend frame's face, transparency and
    corners, even on a look that hides the legend frame. Labels start at
    their markers; adjustText then moves the boxes apart and off the markers'
    full extent and draws a leader line back to each marker. The line and the
    box outline share one stroke in the axes edge color. Labels stay inside
    the axes, so a label near the axes edge can still touch a marker. Call
    last on the figure, after :func:`despine` and every title, label and
    legend: anything added later reshapes the constrained layout and moves
    the labels back together. Requires the ``labels`` extra (``adjustText``).

    With ``offsets``, each label sits at its own fixed offset from its marker
    instead, and adjustText is neither run nor needed. The label's side
    facing the marker anchors it: an offset up and to the right aligns the
    label's bottom left corner, and a zero component centers it on that axis.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes holding ``points``.
    points : matplotlib.collections.PathCollection
        Collection returned by ``ax.scatter``.
    labels : sequence of str
        One label per point, in the order of ``points``.
    offsets : sequence of (float, float), optional
        One ``(dx, dy)`` offset in points per label, in the order of
        ``points``.
    leader : bool, default True
        Draw a line from each label to its marker. With ``offsets``, the line
        stops 1.5 pt short of the marker, and a line shorter than 2 pt is
        left out.
    **kwargs
        Passed to :class:`matplotlib.text.Text` (e.g. ``fontsize=8``). A
        ``bbox`` dict replaces the box; ``bbox=None`` leaves labels bare.
        ``ha`` and ``va`` override the alignment ``offsets`` sets.

    Returns
    -------
    list of matplotlib.text.Text
        The label artists.
    """
    rc = mpl.rcParams
    face = rc["legend.facecolor"]
    edge, width = rc["axes.edgecolor"], 0.5
    # The legend frame's face and corners, even where legend.frameon hides it, with less
    # padding than its borderpad: bigger boxes leave labels at a crowded axes edge no room
    # off the markers. The outline is the leader line's stroke, so the two read as one.
    kwargs = {
        "clip_on": False,
        # The default "normal" spacing sits text on the font's ascent and descent, so
        # the space above and below a label depends on its letters. A numeric spacing
        # splits the line's spare height evenly around the ink.
        "linespacing": 1,
        "bbox": {
            "boxstyle": "round,pad=0.25,rounding_size=0.2"
            if rc["legend.fancybox"]
            else "square,pad=0.25",
            "facecolor": to_rgba(
                rc["axes.facecolor"] if face == "inherit" else face,
                rc["legend.framealpha"],
            ),
            "edgecolor": edge,
            "linewidth": width,
        },
        # Normalized so aliases such as ha= override the alignment set below.
        **cbook.normalize_kwargs(kwargs, Text),
    }
    # FancyArrowPatch stops 2 pt short of the box by default.
    line = {"arrowstyle": "-", "color": edge, "lw": width, "shrinkA": 0}
    radius = np.sqrt(points.get_sizes().max()) / 2
    if offsets is not None:
        return [
            ax.annotate(
                label,
                xy,
                (dx, dy),
                textcoords="offset points",
                # Shorter lines read as a dash after the label.
                arrowprops={**line, "shrinkB": radius + 1.5}
                if leader and np.hypot(dx, dy) >= radius + 3.5
                else None,
                **{
                    "horizontalalignment": ("right", "center", "left")[
                        int(np.sign(dx)) + 1
                    ],
                    "verticalalignment": ("top", "center", "bottom")[
                        int(np.sign(dy)) + 1
                    ],
                    **kwargs,
                },
            )
            for xy, label, (dx, dy) in zip(points.get_offsets(), labels, offsets)
        ]

    from adjustText import adjust_text

    # adjustText measures steps in pixels with screen-sized defaults; convert from points
    # so a 300 dpi figure does not pull labels back onto their markers.
    px = ax.figure.dpi / 72
    clear = (radius + 2) * px
    texts = [
        ax.add_artist(_BoxedText(x, y, label, transform=ax.transData, **kwargs))
        for (x, y), label in zip(points.get_offsets(), labels)
    ]
    # adjustText holds labels inside ax.patch, flush with its edge. Inset the patch by
    # the legend's gap to the axes edge while it runs.
    margin = (
        rc["legend.borderaxespad"]
        * FontProperties(size=kwargs.get("fontsize")).get_size_in_points()
        * px
    )
    bounds = ax.patch.get_bbox().bounds
    ax.patch.set_bounds(
        margin / ax.bbox.width,
        margin / ax.bbox.height,
        1 - 2 * margin / ax.bbox.width,
        1 - 2 * margin / ax.bbox.height,
    )
    try:
        adjust_text(
            texts,
            objects=points,
            ax=ax,
            expand=(1.2, 1.4),
            force_text=(0.5, 1.0),
            force_static=(0.2, 0.4),
            pull_threshold=clear,
            max_move=10 * px,
            min_arrow_len=clear,
            # adjustText's default is a 1 s time limit, which made placement depend on CPU speed.
            iter_lim=1000,
            **({"arrowprops": line} if leader else {}),
        )
    finally:
        ax.patch.set_bounds(*bounds)
    return texts


# Backends that stamp the save time unless their metadata key is None.
_DATE_KEYS = {"svg": "Date", "svgz": "Date", "pdf": "CreationDate"}


def save_figure(fig, path, formats=("svg", "png"), **kwargs):
    """Write ``fig`` once per format, SVG and PNG by default.

    Parameters
    ----------
    fig : matplotlib.figure.Figure
        Figure to save.
    path : str or pathlib.Path
        Output path, with or without a suffix naming a format matplotlib can
        write, such as ``.svg`` or ``.pdf``. Any other suffix is part of the
        stem, so ``x.curve`` gives ``x.curve.svg`` and ``x.curve.png``.
        Missing parent directories are created.
    formats : sequence of str, default ("svg", "png")
        File formats to write, in order, e.g. ``("pdf", "png")``.
    **kwargs
        Passed to ``fig.savefig``. SVG and PDF files carry no creation date
        unless ``metadata`` sets one. With the themes' fixed ``svg.hashsalt``,
        reruns write the same bytes.

    Returns
    -------
    list of pathlib.Path
        The written paths, in the order of ``formats``.
    """
    path = Path(path)
    suffix = path.suffix.lower().removeprefix(".")
    stem = (
        path.with_suffix("") if suffix in fig.canvas.get_supported_filetypes() else path
    )
    stem.parent.mkdir(parents=True, exist_ok=True)
    written = []
    for fmt in formats:
        out = Path(f"{stem}.{fmt}")
        opts = dict(kwargs)
        if fmt in _DATE_KEYS:
            opts["metadata"] = {_DATE_KEYS[fmt]: None, **kwargs.get("metadata", {})}
        fig.savefig(out, format=fmt, **opts)
        written.append(out)
    return written


def zero_line(ax, axis="y", **kwargs):
    """Draw a bold line at zero to show where a scale changes sign.

    The line spans the axes, in the axes edge color at twice the grid line
    width. The axis limits widen to include zero.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes to draw on.
    axis : {"y", "x", "both"}, default "y"
        As in ``ax.grid``: ``"y"`` draws the line y = 0, ``"x"`` the line
        x = 0.
    **kwargs
        Passed to ``ax.axhline`` and ``ax.axvline`` (e.g. ``lw=1``).

    Returns
    -------
    list of matplotlib.lines.Line2D
        The y = 0 line, then the x = 0 line, for those drawn.

    Raises
    ------
    ValueError
        If ``axis`` is not ``"x"``, ``"y"`` or ``"both"``.
    """
    if axis not in ("x", "y", "both"):
        raise ValueError(f"axis must be 'x', 'y' or 'both', not {axis!r}")
    # Normalized so aliases such as lw= and c= override the defaults below.
    kwargs = cbook.normalize_kwargs(kwargs, Line2D)
    kwargs.setdefault("color", mpl.rcParams["axes.edgecolor"])
    kwargs.setdefault("linewidth", 2 * mpl.rcParams["grid.linewidth"])
    return [
        draw(0, **kwargs)
        for name, draw in (("y", ax.axhline), ("x", ax.axvline))
        if axis in (name, "both")
    ]
