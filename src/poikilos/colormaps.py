"""Colormaps built from the chalk palette, registered with matplotlib on import.

``chalk-blue``, ``chalk-yellow``, ``chalk-pink``, ``chalk-cyan``, ``chalk-red``, ``chalk-green``,
``chalk-purple`` and ``chalk-orange`` suit strictly positive data on a light background.
Each starts from a faint tint of one cycle color, just visible against the background so
that the lowest value is not mistaken for missing data, fades the color in to full
opacity, then deepens it to a dark shade of the same hue. The map spends its range so
that lightness changes evenly from one end to the other: a light color such as yellow
reaches its own color early and spends most of the map deepening, a darker one such as
blue spends more of it fading in. Their ``-dark`` twins (``chalk-blue-dark`` and so on) do
the same on a dark background but end in a light tint of the hue, because deepening
toward black would lose the range there. The maps follow the order of the chalk cycle:
give consecutive heatmaps consecutive maps.

``chalk-diverging`` runs the cycle's blue through a transparent middle to its pink, for
data centered on zero. It suits both backgrounds.
"""

import matplotlib as mpl
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgb

from .themes import PALETTES

_N = 256
# What the maps are laid out against: the lightness they are spread evenly over is that of
# the color composited on this background.
_LIGHT_BG, _DARK_BG = "#ffffff", "#1e1b18"
# How far, in OKLab x100, the lowest value must stand from the background.
_FLOOR_DE = 6.0
# Lightness of the far end: a dark shade on light backgrounds, a pale tint on dark ones.
_DEEP_L = 0.40
_TINT_L, _TINT_CHROMA = 0.93, 0.5


def _oklab(rgb):
    r, g, b = (
        np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) for c in rgb
    )
    l = np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def _to_oklch(rgb):
    lightness, a, b = _oklab(rgb)
    return lightness, float(np.hypot(a, b)), float(np.arctan2(b, a))


def _over(rgb, alpha, background):
    """A color of the given opacity drawn over a background."""
    return alpha * np.asarray(rgb) + (1 - alpha) * np.asarray(background)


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
    """A faint tint of the color, faded in, then deepened (or paled if dark): even in lightness."""
    base = np.array(to_rgb(color))
    background = np.array(to_rgb(_DARK_BG if dark else _LIGHT_BG))
    lightness, chroma, hue = _to_oklch(base)
    end = (
        _from_oklch(_TINT_L, chroma * _TINT_CHROMA, hue)
        if dark
        else _from_oklch(_DEEP_L, chroma, hue)
    )
    # The faintest opacity that still stands out from the background.
    ref = np.array(_oklab(background))
    low, high = 0.0, 1.0
    for _ in range(40):
        mid = (low + high) / 2
        gap = np.linalg.norm(np.array(_oklab(_over(base, mid, background))) - ref) * 100
        low, high = (mid, high) if gap < _FLOOR_DE else (low, mid)
    floor = high
    # The path: fade the color in from the floor, then blend toward the far end in OKLCH
    # lightness so the hue holds. Each step is a color and an opacity.
    end_l, end_c, _ = _to_oklch(end)
    steps = []
    for alpha in np.linspace(floor, 1, 200):
        steps.append((*base, alpha))
    for f in np.linspace(0, 1, 201)[1:]:
        color = _from_oklch(
            lightness + f * (end_l - lightness), chroma + f * (end_c - chroma), hue
        )
        steps.append((*color, 1.0))
    path = np.array(steps)
    # How light each step looks drawn over the background; it only moves one way.
    seen = np.array([_oklab(_over(row[:3], row[3], background))[0] for row in path])
    seen = (
        np.maximum.accumulate(seen)
        if seen[-1] > seen[0]
        else np.minimum.accumulate(seen)
    )
    # Place the map's entries at equal steps of that lightness.
    order = np.argsort(seen)
    target = np.linspace(seen[0], seen[-1], _N)
    index = np.interp(target, seen[order], order.astype(float))
    rgba = np.column_stack(
        [np.interp(index, np.arange(len(path)), path[:, k]) for k in range(4)]
    )
    return LinearSegmentedColormap.from_list(name, rgba, N=_N)


def _diverging(low, high, name):
    t = np.linspace(0, 1, _N)
    # The middle is fully transparent. Its color is the end's own, so it never tints it.
    # One row per entry, because matplotlib 3.11.0 rejects two stops at 0.5.
    rgb = np.where(t[:, None] < 0.5, to_rgb(low), to_rgb(high))
    rgba = np.column_stack([rgb, np.abs(2 * t - 1)])
    return LinearSegmentedColormap.from_list(name, rgba, N=_N)


def _register():
    palette = PALETTES["chalk"]
    names = {hex_: name for name, hex_ in palette.colors.items()}
    for hex_ in palette.cycle:
        for dark, suffix in ((False, ""), (True, "-dark")):
            name = f"chalk-{names[hex_]}{suffix}"
            mpl.colormaps.register(_ramp(hex_, name, dark), name=name, force=True)
    mpl.colormaps.register(
        _diverging(palette.colors["blue"], palette.colors["pink"], "chalk-diverging"),
        name="chalk-diverging",
        force=True,
    )


_register()
