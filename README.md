# poikilos

Matplotlib themes, plus five helpers for publication figures. *Poikilos* is
Greek for many-colored.

A theme is a look (fonts, spines, ticks, sizes) plus a palette (colors). Any
look takes any palette.

| Theme | Look | Palette |
| --- | --- | --- |
| `plain`, `plain-dark` | plain | matplotlib's tab10 on white or `#242424` |
| `rose-pine`, `rose-pine-moon`, `rose-pine-dawn` | plain | [Rosé Pine](https://rosepinetheme.com) |
| `lilaq`, `lilaq-moon` | lilaq | [lilaq](https://lilaq.org) 0.6.0, default and moon |
| `chalk`, `chalk-dark` | chalk | seaborn's whitegrid greys with trimmed axis lines on white, or the same cycle on warm black `#1e1b18`; an eight-color pastel cycle |
| `zed` | zed | Illustrator's CMYK swatches, warm black `#231F20` |

| Light | Dark |
| --- | --- |
| ![plain](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/plain.png) | ![plain-dark](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/plain-dark.png) |
| ![rose-pine-dawn](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/rose-pine-dawn.png) | ![rose-pine](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/rose-pine.png) |
| ![lilaq](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/lilaq.png) | ![lilaq-moon](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/lilaq-moon.png) |
| ![chalk](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/chalk.png) | ![chalk-dark](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/chalk-dark.png) |
| ![zed](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/zed.png) | |

[`rose-pine-moon`](https://github.com/ramirc0/poikilos/blob/main/assets/gallery/rose-pine-moon.png)
has its own gallery image.

## Install

```bash
uv add "poikilos @ git+https://github.com/ramirc0/poikilos"
uv add "poikilos[labels] @ git+https://github.com/ramirc0/poikilos"  # adds adjustText for label_points
uv add "poikilos[plotly] @ git+https://github.com/ramirc0/poikilos"  # adds plotly for poikilos.plotly
```

Needs Python 3.11 and matplotlib 3.11 or later.

## Usage

```python
import matplotlib.pyplot as plt

import poikilos as pk

pk.use("rose-pine")

fig, ax = plt.subplots()
ax.plot([0, 1, 2], [0, 1, 0])
pk.despine(ax)
pk.save_figure(fig, "results/plot")  # writes plot.svg and plot.png
```

`use()` resets every style rcParam to matplotlib's default, then applies the
theme. It leaves the backend alone, so it works before or after importing
pyplot. Importing `poikilos` changes nothing.

For one figure in another theme, use `context()`. It restores the previous
rcParams on exit. Save inside the block, because matplotlib reads fonts when
it draws and `savefig.dpi` when it saves. A notebook draws a figure after the
block exits, with the outer rcParams. Call `use()` in notebooks instead.

```python
with pk.context("lilaq"):
    fig, ax = plt.subplots()
    ax.plot(x, y)
    pk.save_figure(fig, "results/lilaq")
```

### Mixing and overrides

`palette=` puts another palette on a theme's look. `rc=` sets any rcParams on
top. `use()`, `context()` and `rc_params()` all take both.

`outlines=True` is on by default. A palette that names an outline color, as `chalk`
and `chalk-dark` do, draws it around bars, histograms and scatter markers at 0.75 pt. Span
highlights and filled bands (`axvspan`, `fill_between`) get none: `trim_spines` takes
the default outline off them. `outlines=False` leaves them without an edge, as
matplotlib does. For histograms, pass `histtype="stepfilled"`, so the outline
follows the distribution's silhouette. The default `"bar"` outlines every bin. Other themes have no outline, so the argument changes nothing for
them.

```python
pk.use("chalk", outlines=False)
```

```python
pk.use("lilaq", palette="rose-pine-dawn")  # lilaq look, Rosé Pine Dawn colors
pk.use("plain", rc={"axes.grid": True})
```

`use()` validates everything before it touches matplotlib. A misspelled key in
`rc` raises `KeyError` and a bad value raises `ValueError`. Either way the
current rcParams stay as they were. The next `use()` resets any rcParam you set
by hand, so set them after `use()` or pass them in `rc`.

seaborn's `set_theme()` also resets rcParams. Call it before `pk.use()`.

`pk.rc_params(theme, palette=None, outlines=True)` returns a theme's rcParams as a dict
without applying them.

All three default to `zed`, so `pk.use()` applies it.

### Palettes as data

Palettes are TOML files in `src/poikilos/palettes/`. `pk.PALETTES` holds them
with every color resolved to hex:

```python
dawn = pk.PALETTES["rose-pine-dawn"]
dawn.background  # '#faf4ed'
dawn.cycle  # ('#b4637a', '#ea9d34', ...)
dawn.colors["love"]  # '#b4637a', by the palette's own name
```

`pk.THEMES` maps each theme name to its `(look, palette)` pair.

A palette sets root colors: background, foreground, frame, ticks, grid,
legend edge, boxplot median and mean, and the cycle. Legend face, title,
`savefig` and hatch colors inherit from those. An `rc=` override of a root
color therefore carries through to them.

A palette may also set optional roles. `scatter_edge` is the edge of scatter
markers. A palette without it keeps matplotlib's default, the face color.
`outline` is the edge of every filled shape. Scatter markers take it over
`scatter_edge`. A palette without it leaves filled shapes without an edge.
`cmap` names the default colormap, `image.cmap`. A palette without it keeps
matplotlib's viridis.

### Plotly

`poikilos.plotly` is an opt-in module. Install the `plotly` extra and import it
by name. `template(theme)` builds a plotly template from the same theme, so
interactive figures match the static ones. It reads matplotlib's defaults with
the theme on top: fonts, colors, spines, inward or outward ticks, line widths,
the cycle and `image.cmap` as the sequential colorscale. A palette's outline
becomes the line around bars and scatter markers (plotly can only outline each
histogram bin, so histograms get none), and
`template(theme, outlines=False)` omits it. Sizes convert from points to CSS
pixels at 96/72.

```python
import plotly.graph_objects as go
import plotly.io as pio

from poikilos import plotly as pkp

fig = go.Figure(go.Scatter(y=[1, 3, 2]), layout={"template": pkp.template("zed")})
pio.templates.default = pkp.template("zed")  # or for every figure
```

Plotly cannot move spines off the data area, so `despine`'s offset has no
equivalent.

![zed in plotly](https://raw.githubusercontent.com/ramirc0/poikilos/main/assets/gallery/plotly/zed.png)

[`assets/gallery/plotly`](https://github.com/ramirc0/poikilos/tree/main/assets/gallery/plotly)
has every theme. Plotly cycles colors across the whole figure, so the gallery
picks each panel's colors to restart the cycle per panel, as matplotlib does.

## Helpers

- `despine(ax, categorical_x=False, categorical_y=False, offset=10)` fits each
  continuous axis to its data and widens it to the enclosing ticks. It then
  offsets the left and bottom spines by `offset` points and trims them to the
  end ticks. The top and
  right spines and their ticks go. Pass `categorical_x=True` for bar charts,
  `categorical_y=True` for horizontal bars, and both for heatmaps. A categorical
  axis has no spine or offset, so its labels sit by the data. Call it after
  everything on the figure is drawn. It picks ticks for the axes size after
  layout.
- `fit_legend(fig)` grows the figure by the room legends outside the axes
  take. Constrained layout otherwise keeps `figsize` and shrinks the axes, so
  a square plot turns into a rectangle. The figure ends up larger than
  `figsize`. Call it after adding every legend, before `despine`.
- `label_points(ax, points, labels, offsets=None, leader=True, **text_kwargs)`
  labels the collection
  `ax.scatter` returns. Each label sits in a box outlined like its leader
  line, or stays bare with `bbox=None`. It moves labels off each other and off
  the markers, but a label can still touch a marker. That happens most near
  the edge of the axes, since labels stay inside them. Call it last, after
  `despine` and every title and legend. Needs the `labels` extra.
  `offsets=[(dx, dy), ...]`, in points, fixes each label's place instead and
  needs no extra. `leader=False` drops the leader lines.
- `save_figure(fig, path, formats=("svg", "png"), **savefig_kwargs)` writes
  `path.svg` and `path.png`, or one file per entry in `formats`. It drops a
  suffix that names a format, such as `.svg` or `.pdf`, and keeps any other
  dots, so `x.curve` gives `x.curve.svg` and `x.curve.png`.
- `colorbar(mappable, ax=None, *, width=0.045, pad=0.04, **kwargs)` adds a
  colorbar without an outline, as tall as the axes as drawn. `fig.colorbar` is
  as tall as the box the layout gave the axes, so beside a fixed-aspect image
  such as `imshow`'s it ends up taller than the image.
- `trim_spines(ax, categorical_x=False, categorical_y=False, *, categorical_line=False, offset=8)` fits each
  continuous axis to its data, for looks that draw a bottom and a left axis
  line (`chalk`). The limits are the first and last tick, widened to hold all the
  data, the axis line runs between the ticks, and the tick marks get round ends. An end tick is the tick
  nearest the data's edge when that is within 15% of the spacing between ticks,
  and otherwise the first tick beyond the edge. Each axis line stands `offset` points
  (8 by default, 0 for none) off the plot area, so the lines do not meet at a corner and
  the grid ends at the end ticks. The gap clears the data where an axis starts: the limit
  there is the end tick, with no room past zero and none for a marker that fits in the
  gap. A line that a filled shape rests on stays on the plot area: the x line of a bar
  chart or a histogram sits at y = 0, and the y line of a horizontal bar chart at x = 0.
  A bar rests on a line by its base, not its side, and a span rests on none. Bars on a log axis run off the scale and count as resting. Axes that share limits, and their twins, get one placement. Where the limits cut data off, such as a zoom, clipping stays on and the start keeps its room.
  At an end with no line offset from it, a line or a point that falls exactly
  on zero keeps its tick at zero, and the limit stands out
  15% of a tick spacing past it. Markers have a size, so the limits extend past every
  rendered scatter point or line marker until its edge, not its center, is 15% of a
  tick spacing from the edge of the axes, in both directions. The ticks and the axis line
  stay where they would be without the markers. A filled shape that
  rests on zero, such as a bar, a histogram, an area or an image (`imshow`,
  `pcolormesh`, `contourf`), sits on the axis line: the baseline is at zero, the limit is
  zero. A categorical axis
  (`categorical_x`, `categorical_y`, both for a heatmap) gets no axis line and no tick
  marks, only its labels, 6 pt from the axes, and its limits are left alone. The value
  axis beside it then has no line to stand clear of, so data on zero sits on the edge
  of the axes with no room past it. `categorical_line=True` keeps the full-width line
  and the tick marks. An axis whose limits were set by hand keeps them. A twin axes (`twinx`) gets its own line and tick marks on the right. Unlike `despine`, its offset is 8 pt and it keeps a line on the plot area where a filled shape rests on it. Call it after everything
  is drawn.
- `zero_line(ax, axis="y", **line_kwargs)` draws a bold line at zero, for
  values that change sign. It uses the frame color at twice the grid width.
  `axis="x"` draws x = 0 and `"both"` draws both. The limits widen to include
  zero.

## Recipes per look

Looks only set rcParams. Anything that needs code per axes is a recipe.

**plain.** Call `despine` on every axes. Without it you get matplotlib's
default frame minus the top and right spines. `despine` styles the left and
bottom spines only, so style a twin axes by hand:

```python
ax2 = ax.twinx()
ax2.plot(x, y2, clip_on=False)  # despine never sees the twin
ax2.set_ylim(0, 100)  # limits on ticks, so the spine ends on one
ax2.spines[["left", "bottom"]].set_visible(False)
ax2.spines["right"].set_visible(True)  # the look hides right spines
ax2.spines["right"].set_position(("outward", 10))
pk.despine(ax)  # last, once the twin is drawn
```

**lilaq.** lilaq's tick steps and dotted lines take a few lines of code:

```python
from matplotlib.ticker import MaxNLocator, NullLocator

ax.plot(x, y, marker="o")  # lilaq draws a dot at every data point
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(MaxNLocator(7, steps=[1, 2, 5, 10]))
ax.xaxis.set_minor_locator(NullLocator())  # instead, on a categorical axis
```

lilaq rounds the step to 1, 2 or 5 and scales the tick count with the axis
length. That gives about five ticks on its default 6 × 4 cm plot, where
`nbins=7` switches steps at nearly the same data ranges. On axes of another
size, lilaq picks a different count. The dots stay out of the look
on purpose. A `marker` in `axes.prop_cycle` makes `plot(color="k")` use up a
cycle slot and beads dense lines. seaborn would also apply it unevenly.
`scatterplot` and `pointplot` drop it. `lineplot` keeps it but leaves it out of
the legend, and without `hue` takes the marker from the wrong cycle slot.

**chalk.** seaborn's `whitegrid`
style with a bottom and a left axis line, outward ticks on the side of the tick
labels, a dashed grid, and a 0.75 pt outline on filled shapes (`#4c4c4c`; `#c0c0c0`
in `chalk-dark`; `outlines=False` turns it off). Call
`pk.trim_spines(ax)` last to fit each continuous axis to its data, with end ticks
at or just beyond it and round tick ends.
Never call `despine` on it, because that offsets the spines a second time and refits the
limits.

```python
ax.xaxis.grid(False)  # categorical x; seaborn's categorical plots already do this
pk.zero_line(ax)  # values change sign; axis="x" for x = 0
pk.trim_spines(ax, categorical_x=True)  # call last; the categories get no line or ticks
```

Heatmaps pass both axes to `trim_spines` (`categorical_x=True, categorical_y=True`),
which leaves labels only, and turn the grid off (`ax.grid(False)`). The look registers opacity colormaps built from
the cycle: `chalk-blue`, `chalk-yellow`, `chalk-pink`, `chalk-cyan`, `chalk-red`,
`chalk-green`, `chalk-purple` and `chalk-orange` start from a faint tint of one color,
fade it in and deepen it to a dark shade of the same hue, for strictly positive
data. Lightness changes evenly along each map, and the lowest value stands out from
the background, so it is not mistaken for missing data. Give consecutive heatmaps consecutive maps. On a dark
background use the `-dark` twins (`chalk-blue-dark`), which end in a pale tint.
`chalk-diverging` runs the blue through a transparent middle to the pink, for data
centered on zero. The theme sets the default: `chalk-blue` or `chalk-blue-dark`.
Draw colorbars with `pk.colorbar(image, ax)`, which has no outline and is as
tall as the heatmap.

Heatmaps need `ax.grid(False)`. To sign positive tick labels on a scale that
runs from − to +:

```python
from matplotlib.ticker import ScalarFormatter


class SignedFormatter(ScalarFormatter):
    def __call__(self, x, pos=None):
        text = super().__call__(x, pos)
        return f"+{text}" if x > 0 and text.strip("0.") else text


ax.xaxis.set_major_formatter(SignedFormatter())
```

It keeps matplotlib's formatting, so `+1.50` sits next to `−0.50`.

**zed.** The zed look reproduces figures drawn in Adobe Illustrator at 1:1:
Helvetica Neue, 0.75 pt spines with 5 pt inward ticks, 8 pt tick labels and
10 pt axis labels. Call `despine` with a 7.5 pt offset on every axes. Pass
scatter colors with `c=`, because `color=` also replaces the white marker edge.
matplotlib ties the scatter edge width to the line width, so pass
`linewidths=0.25` for the look's 0.25 pt edge.

```python
import numpy as np

zed = pk.PALETTES["zed"].colors
ax.scatter(x, y, c=zed["silver"], linewidths=0.25)
ax.set_yticks(np.linspace(0, 1, 6), ["0", "", "", "", "", "1"])  # label the ends only
pk.despine(ax, offset=7.5)
```

Box plots come filled, with a white median and no outliers. Set `widths=0.67`
and color each box. Take black from `zed["black"]`, because matplotlib's
`"black"` is `#000000`. The skill's `references/zed.md` has the other recipes:
direct labels, base-2 log ticks, reference lines, grey bands and panel letters.

**PDF text as TrueType.** `rc={"pdf.fonttype": 42}` embeds fonts as TrueType.
Use it only with a TrueType font. Anthropic Sans Text and New Computer Modern
are CFF (`.otf`) fonts. So is Overpass from Debian's `fonts-overpass` package.
macOS's Helvetica Neue (`HelveticaNeue.ttc`) is TrueType and works.
With them, matplotlib writes CFF outlines into a TrueType font stream. Common
viewers still render that PDF, but it breaks the PDF spec and strict checkers
flag it.

## Fonts

No fonts ship with poikilos. Each look names a fallback chain that ends in a
DejaVu family bundled with matplotlib, so a missing font falls back silently.

- plain: Anthropic Sans Text, Google Sans Flex, Arimo, Arial, DejaVu Sans.
- lilaq: New Computer Modern, Palatino Linotype, P052, DejaVu Serif. Math uses
  matplotlib's bundled Computer Modern.
- chalk: Overpass, Arial, Arimo, DejaVu Sans.
- zed: Helvetica Neue, Helvetica, Nimbus Sans, Arial, DejaVu Sans. Titles use
  the Medium weight. matplotlib 3.11 reads each face of macOS's
  `HelveticaNeue.ttc`. The fallbacks have Helvetica's shapes but no Medium.

matplotlib knows New Computer Modern as `NewComputerModern`. From
[CTAN](https://ctan.org/pkg/newcomputermodern), install only the 10 pt cuts
Typst uses: `NewCM10-Regular.otf`, `NewCM10-Italic.otf`, `NewCM10-Bold.otf`,
`NewCM10-BoldItalic.otf` and `NewCMMath-Regular.otf`. The 8 pt and Book cuts
register under the same family and weight, and matplotlib may pick any of them.

After installing a font, delete matplotlib's font cache so it rescans:

```bash
rm "$(python -c 'import matplotlib; print(matplotlib.get_cachedir())')"/fontlist-*.json
```

Check that a family resolves without falling back:

```python
from matplotlib.font_manager import FontProperties, findfont

findfont(FontProperties(family="NewComputerModern"), fallback_to_default=False)
```

The themes set `svg.fonttype: none`, so an SVG names its font instead of
embedding it. A viewer without the font shows a substitute. PNGs look the same
everywhere.

## Limits

- matplotlib hard-codes the colors of `table` cells, `quiver`, `barbs` and
  `spy`. Palettes do not reach them.
- rcParams cannot fix the size of the data area. The lilaq look's figure size
  gives about lilaq's 6 × 4 cm for a plot with a title and both axis labels.
  The zed look's figure size gives the same plot a 150 pt square.
- Mathtext draws scripts at 70 % of the text size. Illustrator's default, which
  zed copies elsewhere, is 58.3 %.
- matplotlib's `scatter` draws from its own color cycle, separate from `plot`.
- Some cycle colors have under 3:1 contrast with their background, such as two
  petroff10 colors on `lilaq-moon`. `scripts/gallery.py` prints the ratios.
  Text has at least 4.5:1 in every palette, and a test checks it.

## Development

```bash
uv sync
uv run pytest                          # includes image tests against tests/baseline/3.11
uv run ruff check && uv run ruff format --check
uv run python scripts/gallery.py       # regenerate assets/gallery
BROWSER_PATH=<chrome> uv run python scripts/plotly_gallery.py  # assets/gallery/plotly
uv run python scripts/lilaq_parity.py  # compare with lilaq 0.6.0 in build/parity
```

[CHANGELOG.md](https://github.com/ramirc0/poikilos/blob/main/CHANGELOG.md) has
the version history and the versioning rules.

## License

MIT (see `LICENSE`).
