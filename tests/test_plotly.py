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
