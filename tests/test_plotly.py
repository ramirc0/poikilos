import subprocess
import sys

import pytest

import poikilos as pk

go = pytest.importorskip("plotly.graph_objects")
pkp = pytest.importorskip("poikilos.plotly")


def test_zed_template_draws_like_zed():
    layout = pkp.template("zed").layout
    zed = pk.PALETTES["zed"]
    assert layout.font.family.startswith("Helvetica Neue, Helvetica")
    assert layout.font.family.endswith("sans-serif")
    assert layout.font.size == pytest.approx(10 * 4 / 3)
    assert list(layout.colorway) == list(zed.cycle)
    for axis in (layout.xaxis, layout.yaxis):
        assert axis.ticks == "inside"
        assert axis.ticklen == pytest.approx(5 * 4 / 3)
        assert axis.linewidth == pytest.approx(1.0)
        assert axis.tickfont.size == pytest.approx(8 * 4 / 3)
        assert axis.showline
        assert not axis.mirror
        assert not axis.showgrid
    assert layout.legend.borderwidth == 0
    assert layout.title.font.weight == 500


def test_scatter_markers_get_the_palette_edge():
    marker = pkp.template("zed").data.scatter[0].marker
    assert marker.line.color == pk.PALETTES["zed"].scatter_edge
    plain = pkp.template("plain").data.scatter[0].marker
    assert plain.line.width == 0


def test_serif_look_uses_serif_fonts():
    assert pkp.template("lilaq").layout.font.family.endswith("serif")


def test_palette_override_sets_colors():
    layout = pkp.template("zed", palette="rose-pine").layout
    rose_pine = pk.PALETTES["rose-pine"]
    assert list(layout.colorway) == list(rose_pine.cycle)
    assert layout.paper_bgcolor == rose_pine.background


def test_unknown_theme_raises():
    with pytest.raises(ValueError, match="unknown theme"):
        pkp.template("nope")


def test_template_renders():
    fig = go.Figure(go.Scatter(y=[1, 3, 2]), layout={"template": pkp.template()})
    assert "Helvetica Neue" in fig.to_html(include_plotlyjs=False)


def test_import_does_not_load_plotly():
    code = "import sys, poikilos; assert 'plotly' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.mark.parametrize("theme", ["chalk", "chalk-dark"])
def test_chalk_draws_outward_ticks_and_dashes_the_grid(theme):
    for axis in (pkp.template(theme).layout.xaxis, pkp.template(theme).layout.yaxis):
        assert axis.showline
        assert not axis.mirror
        assert axis.ticks == "outside"
        assert axis.showgrid
        assert axis.griddash == "dash"


def test_title_pushes_the_margin():
    assert pkp.template().layout.title.automargin


def test_framed_legend_fills_like_matplotlib():
    assert pkp.template("plain-dark").layout.legend.bgcolor == "rgba(36, 36, 36, 0.8)"
    assert pkp.template("chalk").layout.legend.bgcolor == "rgba(0, 0, 0, 0)"


def test_colormapped_traces_take_the_theme_colormap():
    template = pkp.template()
    sequential = template.layout.colorscale.sequential
    for kind in ("heatmap", "contour", "histogram2d", "histogram2dcontour"):
        assert template.data[kind][0].colorscale == sequential


def test_opacity_colormap_keeps_its_alpha_in_the_colorscale():
    with pk.context("chalk"):
        scale = pkp.template("chalk").layout.colorscale.sequential
    # The lowest stop is a faint tint, not opaque and not transparent.
    assert scale[0][1].startswith("rgba(")
    assert 0 < float(scale[0][1].rstrip(")").split(", ")[-1]) < 1
    assert scale[-1][1] != "#3891e9"


@pytest.mark.parametrize(
    ("theme", "outline"), [("chalk", "#4c4c4c"), ("chalk-dark", "#c0c0c0")]
)
def test_chalk_outlines_bars_and_scatter_markers(theme, outline):
    template = pkp.template(theme)
    width = 0.75 * 96 / 72
    line = template.data.bar[0].marker.line
    assert line.color == outline
    assert line.width == pytest.approx(width)
    # plotly can only outline each bin, so histograms stay without an edge.
    assert not template.data.histogram
    marker_line = template.data.scatter[0].marker.line
    assert marker_line.color == outline
    assert marker_line.width == pytest.approx(width)


def test_plotly_outlines_can_be_turned_off_and_other_themes_have_none():
    off = pkp.template("chalk", outlines=False)
    assert not off.data.bar and not off.data.histogram
    assert off.data.scatter[0].marker.line.width == 0
    assert not pkp.template("plain").data.bar
