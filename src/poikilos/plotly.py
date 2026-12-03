"""Plotly templates that draw like the poikilos themes.

Import this module explicitly. It needs plotly, which the ``plotly`` extra
installs.
"""

import matplotlib as mpl
import numpy as np
import plotly.graph_objects as go
from matplotlib.colors import to_hex, to_rgba
from matplotlib.font_manager import font_scalings, weight_dict

from .themes import rc_params

_DASHES = {
    "-": "solid",
    "solid": "solid",
    "--": "dash",
    "dashed": "dash",
    ":": "dot",
    "dotted": "dot",
    "-.": "dashdot",
    "dashdot": "dashdot",
}


def _css(rgba):
    """A colormap entry as plotly takes it: hex, or ``rgba(...)`` when it is not opaque."""
    red, green, blue, alpha = rgba
    if alpha == 1:
        return to_hex(rgba)
    return (
        f"rgba({round(255 * red)}, {round(255 * green)}, {round(255 * blue)}, {alpha})"
    )


def template(theme="zed", *, palette=None, outlines=True):
    """Return a plotly template that draws like a theme.

    The template carries the theme's fonts, colors, spines, ticks, line widths
    and color cycle, on top of matplotlib's defaults. Point sizes become CSS
    pixels at 96/72. Plotly cannot move spines off the data area, so
    :func:`poikilos.despine`'s offset has no equivalent.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`poikilos.THEMES`.
    palette : str, optional
        A key of :data:`poikilos.PALETTES` that replaces the theme's own palette.
    outlines : bool, default True
        Draw the palette's outline on bars and scatter markers, if it has one.

    Returns
    -------
    plotly.graph_objects.layout.Template
        Pass it as a figure's ``template``, or set it as
        ``plotly.io.templates.default``.

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown.

    Examples
    --------
    >>> import plotly.graph_objects as go
    >>> from poikilos import plotly as pkp
    >>> template = pkp.template("zed")
    >>> fig = go.Figure(go.Scatter(y=[1, 3, 2]), layout={"template": template})
    >>> fig.layout.template.layout.xaxis.ticks
    'inside'
    """
    rc = {**mpl.rcParamsDefault, **rc_params(theme, palette, outlines=outlines)}

    def px(points):
        return points * 96 / 72

    def font_px(key):
        size = rc[key]
        if isinstance(size, str):
            size = font_scalings[size] * rc["font.size"]
        return px(size)

    def color(key, fallback=None):
        value = rc[key]
        return to_hex(rc[fallback] if value == "inherit" else value)

    family = rc["font.family"][0]
    fonts = ", ".join([*rc.get(f"font.{family}", []), family])

    def legend_fill():
        if not rc["legend.frameon"]:
            return "rgba(0, 0, 0, 0)"
        *rgb, alpha = to_rgba(
            color("legend.facecolor", "axes.facecolor"), rc["legend.framealpha"]
        )
        red, green, blue = (round(255 * c) for c in rgb)
        return f"rgba({red}, {green}, {blue}, {alpha})"

    def axis(tick, spine, mirror):
        if not rc[f"{tick}.{spine}"]:
            ticks = ""
        elif rc[f"{tick}.direction"] == "in":
            ticks = "inside"
        else:
            ticks = "outside"
        return {
            "showline": rc[f"axes.spines.{spine}"],
            "mirror": rc[f"axes.spines.{mirror}"],
            "linecolor": color("axes.edgecolor"),
            "linewidth": px(rc["axes.linewidth"]),
            "ticks": ticks,
            "ticklen": px(rc[f"{tick}.major.size"]),
            "tickwidth": px(rc[f"{tick}.major.width"]),
            "tickcolor": color(f"{tick}.color"),
            "tickfont": {
                "size": font_px(f"{tick}.labelsize"),
                "color": color(f"{tick}.labelcolor", f"{tick}.color"),
            },
            "title": {
                "font": {
                    "size": font_px("axes.labelsize"),
                    "color": color("axes.labelcolor"),
                },
                "standoff": px(rc["axes.labelpad"]),
            },
            "showgrid": rc["axes.grid"] and rc["axes.grid.axis"] in ("both", tick[0]),
            "gridcolor": color("grid.color"),
            "gridwidth": px(rc["grid.linewidth"]),
            "griddash": _DASHES[rc["grid.linestyle"]],
            "zeroline": False,
            "automargin": True,
        }

    weight = rc["axes.titleweight"]
    cmap = mpl.colormaps[rc["image.cmap"]]
    sequential = [[x, _css(cmap(x))] for x in np.linspace(0, 1, 11)]
    marker_edge = rc["scatter.edgecolors"]
    layout = {
        "font": {
            "family": fonts,
            "size": font_px("font.size"),
            "color": color("text.color"),
        },
        "paper_bgcolor": color("figure.facecolor"),
        "plot_bgcolor": color("axes.facecolor"),
        "colorway": [to_hex(c) for c in rc["axes.prop_cycle"].by_key()["color"]],
        "colorscale": {"sequential": sequential},
        "xaxis": axis("xtick", "bottom", "top"),
        "yaxis": axis("ytick", "left", "right"),
        "title": {
            "font": {
                "size": font_px("axes.titlesize"),
                "weight": weight_dict.get(weight, weight),
            },
            "automargin": True,
        },
        "legend": {
            "font": {"size": font_px("legend.fontsize")},
            "bgcolor": legend_fill(),
            "bordercolor": color("legend.edgecolor", "axes.edgecolor"),
            "borderwidth": px(rc["axes.linewidth"]) if rc["legend.frameon"] else 0,
        },
        "hoverlabel": {
            "font": {"family": fonts},
            "bgcolor": color("axes.facecolor"),
            "bordercolor": color("axes.edgecolor"),
        },
        "margin": {"l": 4, "r": 4, "t": 4, "b": 4},
    }
    scatter = {
        "line": {"width": px(rc["lines.linewidth"])},
        "marker": {
            "size": px(rc["lines.markersize"]),
            # "face" is matplotlib's default: no separate edge color.
            "line": {"width": 0}
            if marker_edge == "face"
            else {
                # An outline's width is the patch width, as in matplotlib's scatter.
                "width": px(
                    rc["patch.linewidth"]
                    if rc["patch.force_edgecolor"]
                    else rc["lines.markeredgewidth"]
                ),
                "color": to_hex(marker_edge),
            },
        },
    }
    # layout.colorscale reaches only traces with autocolorscale, so set each kind.
    colormapped = {
        kind: [{"colorscale": sequential}]
        for kind in ("heatmap", "contour", "histogram2d", "histogram2dcontour")
    }
    data = {"scatter": [scatter], **colormapped}
    if rc["patch.force_edgecolor"]:
        outline = {
            "line": {
                "color": to_hex(rc["patch.edgecolor"]),
                "width": px(rc["patch.linewidth"]),
            }
        }
        # Not histograms: plotly outlines each bin, and the look outlines the silhouette.
        data["bar"] = [{"marker": outline}]
    return go.layout.Template(layout=layout, data=data)
