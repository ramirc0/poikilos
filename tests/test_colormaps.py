import matplotlib as mpl
import numpy as np
import pytest
from matplotlib.colors import to_hex

import poikilos as pk

CYCLE = ["blue", "yellow", "pink", "cyan", "red", "green", "purple", "orange"]
GRID = np.linspace(0, 1, 101)


def over(cmap, background):
    """Each map entry composited on a background, as it looks drawn."""
    bg = np.array(mpl.colors.to_rgb(background))
    return np.array(
        [a * np.array(c) + (1 - a) * bg for *c, a in (cmap(x) for x in GRID)]
    )


def luminance(rgb):
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return lin @ [0.2126, 0.7152, 0.0722]


def test_one_map_and_one_dark_twin_per_cycle_color_in_cycle_order():
    palette = pk.PALETTES["chalk"]
    assert [to_hex(c) for c in palette.cycle] == [palette.colors[n] for n in CYCLE]
    for name in CYCLE:
        assert f"chalk-{name}" in mpl.colormaps
        assert f"chalk-{name}-dark" in mpl.colormaps


def oklab(rgb):
    """OKLab coordinates of colors given as a (3, n) array."""
    r, g, b = (
        np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) for c in rgb
    )
    l, m, s = (
        np.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b),
        np.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b),
        np.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b),
    )
    return np.array(
        [
            0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s,
        ]
    )


@pytest.mark.parametrize(
    ("suffix", "background"), [("", "#ffffff"), ("-dark", "#1e1b18")]
)
@pytest.mark.parametrize("name", CYCLE)
def test_sequential_map_starts_faint_reaches_the_color_then_deepens_it(
    name, suffix, background
):
    cmap = mpl.colormaps[f"chalk-{name}{suffix}"]
    base = mpl.colors.to_rgb(pk.PALETTES["chalk"].colors[name])
    rgba = np.array([cmap(x) for x in GRID])
    # The lowest value is a tint of the color that stands out from the background, so it
    # is not mistaken for missing data.
    assert 0 < rgba[0, 3] < 1
    bg = np.array(mpl.colors.to_rgb(background))
    lowest = rgba[0, 3] * rgba[0, :3] + (1 - rgba[0, 3]) * bg
    gap = np.linalg.norm(oklab(lowest[:, None]) - oklab(bg[:, None])) * 100
    assert gap >= 5.5
    # Opacity only rises, the color is reached at full opacity, and the far end differs.
    assert np.all(np.diff(rgba[:, 3]) >= -1e-9)
    reached = (rgba[:, 3] > 0.99) & (np.abs(rgba[:, :3] - base).max(axis=1) < 0.01)
    assert reached.any()
    assert np.abs(np.array(cmap(1.0)[:3]) - base).max() > 0.05


@pytest.mark.parametrize(
    ("suffix", "background"), [("", "#ffffff"), ("-dark", "#1e1b18")]
)
@pytest.mark.parametrize("name", CYCLE)
def test_sequential_map_spends_its_range_evenly_in_lightness(name, suffix, background):
    cmap = mpl.colormaps[f"chalk-{name}{suffix}"]
    bg = np.array(mpl.colors.to_rgb(background))
    # Eleven samples, so the 256-entry table does not quantize the steps.
    rgba = np.array([cmap(x) for x in np.linspace(0, 1, 11)])
    seen = oklab((rgba[:, 3:] * rgba[:, :3] + (1 - rgba[:, 3:]) * bg).T)[0]
    steps = np.abs(np.diff(seen))
    # Every step is within 10% of the average one. Pale yellow reaches its color early and
    # spends most of the map deepening; blue spends more of it fading in.
    assert steps.max() < 1.1 * steps.mean()
    assert steps.min() > 0.9 * steps.mean()


@pytest.mark.parametrize("name", CYCLE)
def test_light_map_darkens_monotonically_on_white(name):
    lum = luminance(over(mpl.colormaps[f"chalk-{name}"], "white"))
    assert np.all(np.diff(lum) <= 1e-9)
    # The deeper end widens the range past the palette color's own contrast with white.
    base = luminance(np.array([mpl.colors.to_rgb(pk.PALETTES["chalk"].colors[name])]))[
        0
    ]
    assert (1.05 / (lum[-1] + 0.05)) > 1.05 / (base + 0.05)
    assert 1.05 / (lum[-1] + 0.05) > 5


@pytest.mark.parametrize("name", CYCLE)
def test_dark_map_brightens_monotonically_on_the_dark_background(name):
    lum = luminance(over(mpl.colormaps[f"chalk-{name}-dark"], "#1e1b18"))
    assert np.all(np.diff(lum) >= -1e-9)
    assert (lum[-1] + 0.05) / (
        luminance(np.array([[0.118, 0.106, 0.094]]))[0] + 0.05
    ) > 10


def test_diverging_map_runs_blue_through_a_transparent_middle_to_pink():
    cmap = mpl.colormaps["chalk-diverging"]
    colors = pk.PALETTES["chalk"].colors
    assert to_hex(cmap(0.0)) == colors["blue"] and cmap(0.0)[3] == 1
    assert to_hex(cmap(1.0)) == colors["pink"] and cmap(1.0)[3] == 1
    assert cmap(0.5)[3] < 0.02
    alphas = [cmap(x)[3] for x in GRID]
    assert np.allclose(alphas, alphas[::-1], atol=0.02)


@pytest.mark.parametrize(
    ("theme", "cmap"), [("chalk", "chalk-blue"), ("chalk-dark", "chalk-blue-dark")]
)
def test_chalk_themes_default_to_the_blue_map_for_their_background(theme, cmap):
    assert pk.rc_params(theme)["image.cmap"] == cmap
    assert cmap in mpl.colormaps


def test_a_palette_can_be_mixed_into_another_look_with_its_colormap():
    assert pk.rc_params("zed", palette="chalk-dark")["image.cmap"] == "chalk-blue-dark"
    assert "image.cmap" not in pk.rc_params("zed")
