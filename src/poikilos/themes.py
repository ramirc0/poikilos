"""Themes: a look (fonts, spines, ticks, sizes) plus a palette (colors)."""

import tomllib
from collections.abc import Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

import matplotlib as mpl
import numpy as np
from cycler import cycler
from matplotlib import style
from matplotlib.colors import to_hex, to_rgb
from matplotlib.font_manager import font_scalings, weight_dict

_HERE = Path(__file__).resolve().parent

# Only root keys: legend, title, savefig and hatch colors inherit from these.
_ROLES = {
    "background": (
        "figure.facecolor",
        "figure.edgecolor",
        "axes.facecolor",
        "axes3d.xaxis.panecolor",
        "axes3d.yaxis.panecolor",
        "axes3d.zaxis.panecolor",
    ),
    "foreground": (
        "text.color",
        "axes.labelcolor",
        "xtick.labelcolor",
        "ytick.labelcolor",
        "patch.edgecolor",
        "boxplot.boxprops.color",
        "boxplot.whiskerprops.color",
        "boxplot.capprops.color",
        "boxplot.flierprops.color",
        "boxplot.flierprops.markeredgecolor",
    ),
    "frame": ("axes.edgecolor",),
    "ticks": ("xtick.color", "ytick.color"),
    "grid": ("grid.color",),
    "legend_edge": ("legend.edgecolor",),
    "median": ("boxplot.medianprops.color",),
    "mean": (
        "boxplot.meanprops.color",
        "boxplot.meanprops.markerfacecolor",
        "boxplot.meanprops.markeredgecolor",
    ),
    "scatter_edge": ("scatter.edgecolors",),
}


@dataclass(frozen=True)
class Palette:
    """Colors of a theme, each role resolved to a hex string.

    Attributes
    ----------
    background : str
        Figure face and edge, axes face and 3D panes.
    foreground : str
        Text, tick labels, patch edges and boxplot lines.
    frame : str
        Axes spines.
    ticks : str
        Tick marks.
    grid : str
        Grid lines.
    legend_edge : str
        Legend frame.
    median : str
        Boxplot median line.
    mean : str
        Boxplot mean marker and line.
    cycle : tuple of str
        Property cycle colors, in order.
    colors : Mapping[str, str]
        The palette's own named colors, e.g. ``"love"`` for Rosé Pine.
    scatter_edge : str or None
        Edge of scatter markers. ``None`` keeps matplotlib's default, the
        marker's face color.
    """

    background: str
    foreground: str
    frame: str
    ticks: str
    grid: str
    legend_edge: str
    median: str
    mean: str
    cycle: tuple[str, ...]
    colors: Mapping[str, str]
    scatter_edge: str | None = None


def _load_palette(path):
    data = tomllib.loads(path.read_text())
    colors = {name: to_hex(value) for name, value in data["colors"].items()}

    def resolve(value):
        return colors[value] if value in colors else to_hex(value)

    roles = data["roles"]
    return Palette(
        **{role: resolve(value) for role, value in roles.items() if role != "cycle"},
        cycle=tuple(map(resolve, roles["cycle"])),
        colors=MappingProxyType(colors),
    )


PALETTES = MappingProxyType(
    {
        path.stem: _load_palette(path)
        for path in sorted((_HERE / "palettes").glob("*.toml"))
    }
)

THEMES = MappingProxyType(
    {
        "plain": ("plain", "plain"),
        "plain-dark": ("plain", "plain-dark"),
        "rose-pine": ("plain", "rose-pine"),
        "rose-pine-moon": ("plain", "rose-pine-moon"),
        "rose-pine-dawn": ("plain", "rose-pine-dawn"),
        "lilaq": ("lilaq", "lilaq"),
        "lilaq-moon": ("lilaq", "lilaq-moon"),
        "pgl": ("pgl", "pgl"),
        "zed": ("zed", "zed"),
    }
)


def _get(mapping, name, kind):
    if name not in mapping:
        raise ValueError(f"unknown {kind} {name!r}; choose from {', '.join(mapping)}")
    return mapping[name]


def rc_params(theme="zed", palette=None):
    """Return the rcParams a theme sets.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`THEMES`.
    palette : str, optional
        A key of :data:`PALETTES` that replaces the theme's own palette.

    Returns
    -------
    dict
        The base settings, then the look's, then the palette's colors.

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown.
    """
    look, default = _get(THEMES, theme, "theme")
    colors = _get(PALETTES, default if palette is None else palette, "palette")
    params = {}
    for path in (_HERE / "base.mplstyle", _HERE / "looks" / f"{look}.mplstyle"):
        params.update(mpl.rc_params_from_file(path, use_default_template=False))
    for role, keys in _ROLES.items():
        if (color := getattr(colors, role)) is not None:
            params.update(dict.fromkeys(keys, color))
    params["axes.prop_cycle"] = cycler(color=colors.cycle)
    return params


def use(theme="zed", *, palette=None, rc=None):
    """Reset matplotlib's style to its defaults, then apply a theme.

    Every style rcParam is reset first, so settings made before this call
    are lost; set them after it or pass them in ``rc``. The backend is kept,
    so this works before or after importing ``matplotlib.pyplot``. Invalid
    input raises before any rcParam changes.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`THEMES`.
    palette : str, optional
        A key of :data:`PALETTES` that replaces the theme's own palette.
    rc : dict, optional
        rcParams applied on top of the theme.

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown, or a value in ``rc`` is invalid.
    KeyError
        If a key in ``rc`` is not an rcParam.
    """
    params = mpl.RcParams({**rc_params(theme, palette), **(rc or {})})
    style.use(["default", params])


@contextmanager
def context(theme="zed", *, palette=None, rc=None):
    """Apply a theme inside a ``with`` block and restore rcParams on exit.

    matplotlib reads fonts when it draws and ``savefig.dpi`` when it saves,
    so save figures inside the block. A notebook draws a figure after the block exits, with
    the outer rcParams. Use :func:`use` in notebooks.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`THEMES`.
    palette : str, optional
        A key of :data:`PALETTES` that replaces the theme's own palette.
    rc : dict, optional
        rcParams applied on top of the theme.

    Yields
    ------
    None

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown, or a value in ``rc`` is invalid.
    KeyError
        If a key in ``rc`` is not an rcParam.
    """
    with mpl.rc_context():
        use(theme, palette=palette, rc=rc)
        yield


def plotly_template(theme="zed", *, palette=None):
    """Return a plotly template that draws like a theme.

    The template carries the theme's fonts, colors, spines, ticks, line widths
    and color cycle, on top of matplotlib's defaults. Point sizes become CSS
    pixels at 96/72. Plotly cannot move spines off the data area, so
    :func:`despine`'s offset has no equivalent.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`THEMES`.
    palette : str, optional
        A key of :data:`PALETTES` that replaces the theme's own palette.

    Returns
    -------
    plotly.graph_objects.layout.Template
        Pass it as a figure's ``template``, or set it as
        ``plotly.io.templates.default``.

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown.
    ModuleNotFoundError
        If plotly is not installed. Install ``poikilos[plotly]``.

    Examples
    --------
    >>> import plotly.graph_objects as go
    >>> import poikilos as pk
    >>> template = pk.plotly_template("zed")
    >>> fig = go.Figure(go.Scatter(y=[1, 3, 2]), layout={"template": template})
    >>> fig.layout.template.layout.xaxis.ticks
    'inside'
    """
    import plotly.graph_objects as go

    rc = {**mpl.rcParamsDefault, **rc_params(theme, palette)}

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

    def axis(tick, spine, mirror):
        return {
            "showline": rc[f"axes.spines.{spine}"],
            "mirror": rc[f"axes.spines.{mirror}"],
            "linecolor": color("axes.edgecolor"),
            "linewidth": px(rc["axes.linewidth"]),
            "ticks": "inside" if rc[f"{tick}.direction"] == "in" else "outside",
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
            "zeroline": False,
            "automargin": True,
        }

    weight = rc["axes.titleweight"]
    cmap = mpl.colormaps[rc["image.cmap"]]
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
        "colorscale": {
            "sequential": [[x, to_hex(cmap(x))] for x in np.linspace(0, 1, 11)]
        },
        "xaxis": axis("xtick", "bottom", "top"),
        "yaxis": axis("ytick", "left", "right"),
        "title": {
            "font": {
                "size": font_px("axes.titlesize"),
                "weight": weight_dict.get(weight, weight),
            }
        },
        "legend": {
            "font": {"size": font_px("legend.fontsize")},
            "bgcolor": "rgba(0, 0, 0, 0)",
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
                "width": px(rc["lines.markeredgewidth"]),
                "color": to_hex(marker_edge),
            },
        },
    }
    return go.layout.Template(layout=layout, data={"scatter": [scatter]})


def _luminance(color):
    rgb = np.array(to_rgb(color))
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return linear @ [0.2126, 0.7152, 0.0722]


def _contrast(a, b):
    """WCAG 2 contrast ratio between two colors."""
    hi, lo = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)
