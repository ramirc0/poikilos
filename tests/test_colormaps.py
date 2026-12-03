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
    palette = pk.PALETTES["pgl"]
    assert [to_hex(c) for c in palette.cycle] == [palette.colors[n] for n in CYCLE]
    for name in CYCLE:
        assert f"pgl-{name}" in mpl.colormaps
        assert f"pgl-{name}-dark" in mpl.colormaps


@pytest.mark.parametrize("suffix", ["", "-dark"])
@pytest.mark.parametrize("name", CYCLE)
def test_sequential_map_fades_in_the_color_then_deepens_it(name, suffix):
    cmap = mpl.colormaps[f"pgl-{name}{suffix}"]
    base = pk.PALETTES["pgl"].colors[name]
    assert cmap(0.0)[3] == 0
    assert to_hex(cmap(0.6)) == base and cmap(0.6)[3] == 1
    # Opaque past the color, and transparent at the bottom in the color's own hue.
    assert all(cmap(x)[3] == 1 for x in GRID if x >= 0.6)
    assert all(to_hex(cmap(x)) == base for x in GRID if x <= 0.6)
    assert to_hex(cmap(1.0)) != base


@pytest.mark.parametrize("name", CYCLE)
def test_light_map_darkens_monotonically_on_white(name):
    lum = luminance(over(mpl.colormaps[f"pgl-{name}"], "white"))
    assert np.all(np.diff(lum) <= 1e-9)
    # The deeper end widens the range past the palette color's own contrast with white.
    base = luminance(np.array([mpl.colors.to_rgb(pk.PALETTES["pgl"].colors[name])]))[0]
    assert (1.05 / (lum[-1] + 0.05)) > 1.05 / (base + 0.05)
    assert 1.05 / (lum[-1] + 0.05) > 5


@pytest.mark.parametrize("name", CYCLE)
def test_dark_map_brightens_monotonically_on_the_dark_background(name):
    lum = luminance(over(mpl.colormaps[f"pgl-{name}-dark"], "#1e1b18"))
    assert np.all(np.diff(lum) >= -1e-9)
    assert (lum[-1] + 0.05) / (
        luminance(np.array([[0.118, 0.106, 0.094]]))[0] + 0.05
    ) > 10


def test_diverging_map_runs_blue_through_a_transparent_middle_to_pink():
    cmap = mpl.colormaps["pgl-diverging"]
    colors = pk.PALETTES["pgl"].colors
    assert to_hex(cmap(0.0)) == colors["blue"] and cmap(0.0)[3] == 1
    assert to_hex(cmap(1.0)) == colors["pink"] and cmap(1.0)[3] == 1
    assert cmap(0.5)[3] < 0.02
    alphas = [cmap(x)[3] for x in GRID]
    assert np.allclose(alphas, alphas[::-1], atol=0.02)


@pytest.mark.parametrize(
    ("theme", "cmap"), [("pgl", "pgl-blue"), ("pgl-dark", "pgl-blue-dark")]
)
def test_pgl_themes_default_to_the_blue_map_for_their_background(theme, cmap):
    assert pk.rc_params(theme)["image.cmap"] == cmap
    assert cmap in mpl.colormaps


def test_a_palette_can_be_mixed_into_another_look_with_its_colormap():
    assert pk.rc_params("zed", palette="pgl-dark")["image.cmap"] == "pgl-blue-dark"
    assert "image.cmap" not in pk.rc_params("zed")
