"""Colormaps built from the pgl palette, registered with matplotlib on import.

``pgl-blue``, ``pgl-yellow``, ``pgl-pink``, ``pgl-cyan``, ``pgl-red``, ``pgl-green``,
``pgl-purple`` and ``pgl-orange`` suit strictly positive data on a light background.
Each fades one cycle color in from fully transparent, so the lowest values take the
background, reaches the color itself 60% of the way up, then deepens it to a dark shade
of the same hue. Their ``-dark`` twins (``pgl-blue-dark`` and so on) do the same on a
dark background but end in a light tint of the hue, because deepening toward black
would lose the range there. The maps follow the order of the pgl cycle: give
consecutive heatmaps consecutive maps.

``pgl-diverging`` runs the cycle's blue through a transparent middle to its pink, for
data centered on zero. It suits both backgrounds.
"""

import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb

from .themes import PALETTES

_N = 256
# Where the ramp reaches the palette color, as a fraction of the map.
_BASE_AT = 0.6
# Lightness of the far end: a dark shade on light backgrounds, a pale tint on dark ones.
_DEEP_L = 0.40
_TINT_L, _TINT_CHROMA = 0.93, 0.5


def _to_oklch(rgb):
    r, g, b = (
        np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) for c in rgb
    )
    l = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b_ = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return lightness, float(np.hypot(a, b_)), float(np.arctan2(b_, a))


def _from_oklch(lightness, chroma, hue):
    """sRGB for an OKLCH color, with the chroma lowered until it fits the gamut."""
    while True:
        a, b = chroma * np.cos(hue), chroma * np.sin(hue)
        l = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
        lin = np.array(
            [
                4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
                -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
                -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
            ]
        )
        if (lin.min() >= -1e-6 and lin.max() <= 1 + 1e-6) or chroma <= 0:
            lin = np.clip(lin, 0, 1)
            return np.where(
                lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055
            )
        chroma -= 0.002


def _ramp(color, name, dark):
    """Opacity 0 to 1 to the color, then on to a deeper shade (or a paler tint if dark)."""
    base = np.array(to_rgb(color))
    lightness, chroma, hue = _to_oklch(base)
    end = (
        _from_oklch(_TINT_L, chroma * _TINT_CHROMA, hue)
        if dark
        else _from_oklch(_DEEP_L, chroma, hue)
    )
    t = np.linspace(0, 1, _N)
    rise = np.clip(t / _BASE_AT, 0, 1)
    # Past the color, blend toward the far end in OKLCH lightness so the hue holds.
    far = np.clip((t - _BASE_AT) / (1 - _BASE_AT), 0, 1)
    end_l, end_c, _ = _to_oklch(end)
    colors = [
        base
        if f == 0
        else _from_oklch(
            lightness + f * (end_l - lightness), chroma + f * (end_c - chroma), hue
        )
        for f in far
    ]
    rgba = np.column_stack([np.array(colors), rise])
    return LinearSegmentedColormap.from_list(name, rgba, N=_N)


def _diverging(low, high, name):
    t = np.linspace(0, 1, _N)
    # The middle is fully transparent. Its color is the end's own, so it never tints it.
    # One row per entry, because matplotlib 3.11.0 rejects two stops at 0.5.
    rgb = np.where(t[:, None] < 0.5, to_rgb(low), to_rgb(high))
    rgba = np.column_stack([rgb, np.abs(2 * t - 1)])
    return LinearSegmentedColormap.from_list(name, rgba, N=_N)


def _register():
    palette = PALETTES["pgl"]
    names = {hex_: name for name, hex_ in palette.colors.items()}
    for hex_ in palette.cycle:
        for dark, suffix in ((False, ""), (True, "-dark")):
            name = f"pgl-{names[hex_]}{suffix}"
            mpl.colormaps.register(_ramp(hex_, name, dark), name=name, force=True)
    mpl.colormaps.register(
        _diverging(palette.colors["blue"], palette.colors["pink"], "pgl-diverging"),
        name="pgl-diverging",
        force=True,
    )


_register()
