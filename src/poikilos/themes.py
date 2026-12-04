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
    # Applied after foreground, which also sets patch.edgecolor. Skipped when outlines are off.
    "outline": ("patch.edgecolor", "scatter.edgecolors"),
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
    outline : str or None
        Edge color of bars, histograms and scatter markers. A palette
        that sets it turns those edges on; ``None`` keeps matplotlib's default, no edge.
    cmap : str or None
        Name of the default colormap, ``image.cmap``. ``None`` keeps matplotlib's
        default. The name must be registered with matplotlib when the theme is
        used, as :mod:`poikilos.colormaps` does for the chalk maps.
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
    cmap: str | None = None
    outline: str | None = None


def _load_palette(path):
    data = tomllib.loads(path.read_text())
    colors = {name: to_hex(value) for name, value in data["colors"].items()}

    def resolve(value):
        return colors[value] if value in colors else to_hex(value)

    roles = data["roles"]
    return Palette(
        **{
            role: resolve(value)
            for role, value in roles.items()
            if role not in ("cycle", "cmap")
        },
        cmap=roles.get("cmap"),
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
        "chalk": ("chalk", "chalk"),
        "chalk-dark": ("chalk", "chalk-dark"),
        "zed": ("zed", "zed"),
    }
)


def _get(mapping, name, kind):
    if name not in mapping:
        raise ValueError(f"unknown {kind} {name!r}; choose from {', '.join(mapping)}")
    return mapping[name]


def rc_params(theme="zed", palette=None, *, outlines=True):
    """Return the rcParams a theme sets.

    Parameters
    ----------
    theme : str, default "zed"
        A key of :data:`THEMES`.
    palette : str, optional
        A key of :data:`PALETTES` that replaces the theme's own palette.
    outlines : bool, default True
        Draw the palette's outline on filled shapes, if it has one. ``False`` leaves them
        without an edge, as matplotlib does.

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
        if role == "outline" and not outlines:
            continue
        if (color := getattr(colors, role)) is not None:
            params.update(dict.fromkeys(keys, color))
    if colors.outline is not None and outlines:
        # patch.edgecolor alone only reaches shapes with no face color of their own.
        params["patch.force_edgecolor"] = True
    if colors.cmap is not None:
        params["image.cmap"] = colors.cmap
    params["axes.prop_cycle"] = cycler(color=colors.cycle)
    return params


def use(theme="zed", *, palette=None, rc=None, outlines=True):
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
    outlines : bool, default True
        Draw the palette's outline on filled shapes, if it has one (``chalk``, ``chalk-dark``).
        ``False`` leaves bars, histograms and the like without an edge.

    Raises
    ------
    ValueError
        If ``theme`` or ``palette`` is unknown, or a value in ``rc`` is invalid.
    KeyError
        If a key in ``rc`` is not an rcParam.
    """
    params = mpl.RcParams(
        {**rc_params(theme, palette, outlines=outlines), **(rc or {})}
    )
    style.use(["default", params])


@contextmanager
def context(theme="zed", *, palette=None, rc=None, outlines=True):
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
    outlines : bool, default True
        Draw the palette's outline on filled shapes, if it has one (``chalk``, ``chalk-dark``).
        ``False`` leaves bars, histograms and the like without an edge.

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
        use(theme, palette=palette, rc=rc, outlines=outlines)
        yield


def _luminance(color):
    rgb = np.array(to_rgb(color))
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return linear @ [0.2126, 0.7152, 0.0722]


def _contrast(a, b):
    """WCAG 2 contrast ratio between two colors."""
    hi, lo = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)
