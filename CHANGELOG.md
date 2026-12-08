# Changelog

Versions follow [Semantic Versioning](https://semver.org). The public API is
every name in `poikilos.__all__`, `poikilos.plotly.template`, every theme name
and each theme's look.

- Renaming or removing a theme, or any public name, is a major release. Each
  such change goes under "Breaking".
- A new theme, palette, look or helper is a minor release.
- A visual change to an existing theme is a minor release. It comes with new
  image baselines and a line here.
- A bug fix that leaves the API and the looks alone is a patch release.

## 2.1.0 (unreleased)

### Added

- `trim_spines` takes `offset`, the distance in points between the plot area and each
  axis line. The default is 8. `offset=0` gives the 2.0.0 placement.

### Changed

- `trim_spines` stands each axis line 8 pt off the plot area. On `chalk` and
  `chalk-dark` the left and bottom lines no longer meet at a corner, and the dashed
  grid ends at the end ticks.
- A line that a filled shape rests on stays on the plot area. A histogram or a bar
  chart keeps its x line at y = 0 and offsets its y line. A horizontal bar chart does
  the reverse. A bar rests by its base, not its side. Bars on a log axis count as
  resting. A categorical axis still has no line.
- The gap clears the data where an axis starts, so the limit there is the end tick. A
  point on zero gets no room past it, and a marker gets room only for what reaches
  past the gap. Where the limits cut data off, such as a zoom, the start keeps its room.
- Axes that share limits, and their twins, place their lines together.
- A span (`axvspan`, `axhspan`) no longer counts as a filled shape that rests on zero,
  so data on zero beside a span gets its room back.

### Fixed

- `trim_spines` draws the grid line on an end tick whole. The axes clipped its outer
  half, which left it half as thick as the others.
- `trim_spines` puts bars that hang from zero on an inverted axis on the axis line.

## 2.0.0 (2026-12-04)

### Breaking

- Themes `pgl` and `pgl-dark` are now `chalk` and `chalk-dark`. The look, the
  palettes and the colormaps take the new name too: look `chalk`, palettes
  `chalk` and `chalk-dark`, and colormaps `chalk-blue`, `chalk-blue-dark`,
  `chalk-diverging` and the rest in place of `pgl-*`. The old names are gone.
  Nothing about the drawing changes.

## 1.4.0 (2026-12-03)

### Added

- `outlines=True` on `use`, `context`, `rc_params` and `poikilos.plotly.template`. A
  palette can name an `outline` color, which becomes the edge of bars, histograms
  and scatter markers. `trim_spines` takes it off span highlights and filled bands
  (`axvspan`, `fill_between`, `stackplot`), which it also reaches. A histogram outlines its silhouette with
  `histtype="stepfilled"`, and every bin with the default. `outlines=False` leaves them without an edge. `pgl` outlines
  at 0.75 pt in `#4c4c4c`, and `pgl-dark` in `#c0c0c0`, the same lightness distance from
  its background. Pale fills such as yellow at 0.7 opacity (1.30:1 on white) otherwise
  fade into the page. Other themes are unchanged.
- Colormaps `pgl-blue`, `pgl-yellow`, `pgl-pink`, `pgl-cyan`, `pgl-red`,
  `pgl-green`, `pgl-purple` and `pgl-orange` start from a faint tint of one
  cycle color, fade it in and deepen it to a dark shade of the same hue, with
  lightness changing evenly along the map. The lowest value stands out from the
  background, so it is not mistaken for missing data. Their `-dark` twins end in a pale tint instead, for dark
  backgrounds. `pgl-diverging` runs the blue through a transparent middle to
  the pink. They are registered with matplotlib on import, and the plotly
  template keeps their alpha.
- `poikilos.colorbar(mappable, ax=None)` adds a colorbar without an outline that is
  as tall as the axes as drawn, so beside a fixed-aspect image it matches the image.
- A palette can name its default colormap (`cmap` in its roles), which sets
  `image.cmap`. `pgl` uses `pgl-blue` and `pgl-dark` uses `pgl-blue-dark`.
- `poikilos.trim_spines(ax, categorical_x=False, categorical_y=False,
  categorical_line=False)` fits each
  continuous axis to its data. The limits are the first and last tick, widened to
  hold all the data, the axis line runs between the ticks and the tick marks get
  round ends. An end tick is
  the tick nearest the data's edge when that is within 15% of the spacing
  between ticks, and otherwise the first tick beyond it. A line or a point that
  falls exactly on zero at the end of an axis keeps its tick at zero and the
  limit stands out 15% of a tick spacing past it. Markers are drawn whole: the
  limits extend past every scatter point and line marker until its rendered edge is
  15% of a tick spacing from the edge of the axes, in both directions, while the
  ticks and the axis line stay where they would be. A filled shape that rests on
  zero (a bar, a histogram, an area, an image, a `pcolormesh`, a `contourf`) sits on
  the axis line, with the limit at
  zero. A categorical axis gets no axis line and no tick marks, only its labels,
  and keeps its limits; the value axis beside it then has no room past zero.
  `categorical_line=True` keeps the line and the ticks. An axis with limits set
  by hand keeps its limits. A twin axes (`twinx`) gets its own line and tick
  marks on the right.
  `colorbar` rounds its ticks too.
- Theme `pgl-dark` and palette `pgl-dark`: the pgl cycle and look on warm
  black `#1e1b18`. The cycle keeps its hexes, and each color clears 3:1 on the
  background. `near_white` takes the place of `near_black`.

### Changed

- The `pgl` and `pgl-dark` boxplot median is the cycle's blue and the mean marker its
  pink, in place of orange and green.
- The `pgl` look draws a bottom and a left axis line with outward ticks, in place
  of no spines and no ticks, and its default colormap is `pgl-blue` (`pgl-blue-dark` on `pgl-dark`). The plotly
  template shows the same lines and outward ticks, but plotly cannot trim an
  axis line to its ticks.
- The `pgl` cycle is now eight pastel colors (blue, yellow, pink, cyan, red,
  green, purple, orange) in place of tab10. The palette also names
  `light_gray`, `dark_gray` and `near_black` for context, baselines and text;
  they are not in the cycle. `pk.PALETTES["pgl"].colors` no longer has `brown`,
  `gray` or `olive`. The cycle has eight colors where tab10 had ten, so a ninth
  series repeats the first color. The pgl image baseline and gallery are redrawn.

## 1.3.0 (2026-11-14)

### Added

- `poikilos.plotly.template(theme, palette=None)` returns a plotly template
  with the theme's fonts, colors, spines, ticks, line widths and cycle. Point
  sizes become CSS pixels at 96/72. The module is opt-in. The `plotly` extra
  installs plotly.

## 1.2.1 (2026-11-12)

### Fixed

- `fit_legend` grows only the side the legend takes room from when the axes
  have a fixed aspect. It used to grow both sides and leave blank bands.
- `fit_legend` keeps each axes at its size next to a colorbar or with a
  legend between subplots. It used to measure the axes together and miss the
  room taken between them.

## 1.2.0 (2026-10-21)

### Added

- `use()`, `context()` and `rc_params()` default to the `zed` theme.

## 1.1.0 (2026-10-17)

### Added

- Theme `zed`: figures drawn in Illustrator at 1:1. Helvetica Neue, 0.75 pt
  spines with 5 pt inward ticks, and Illustrator's CMYK swatches with a warm
  black. Pair it with `despine(ax, offset=7.5)`.
- `despine(..., offset=10)` sets the distance in points between the data area
  and the spines.
- Palettes may set `scatter_edge`, the edge color of scatter markers.
  `Palette.scatter_edge` is `None` for palettes that leave it out.

## 1.0.0 (2026-10-17)

`matplotlib-rosepine` 0.2.0 is now `poikilos` 1.0.0. The distribution and the
import package are both `poikilos`. The rename breaks code written for 0.2.0,
so the major version goes up.

### Breaking

| `matplotlib_rosepine` 0.2.0 | `poikilos` 1.0.0 |
| --- | --- |
| `import matplotlib_rosepine as rp` | `import poikilos as pk` |
| `rp.apply_style(v)` before importing pyplot | `pk.use(v)`, before or after importing pyplot |
| `rp.style_path(v)` | `pk.rc_params(v)` returns the settings as a dict |
| `rp.VARIANTS` | `pk.THEMES` (now 8 themes) |
| `rp.register()`, `plt.style.use("rose-pine")` | removed; use `pk.use("rose-pine")` |
| Rosé Pine hex values copied by hand | `pk.PALETTES["rose-pine-dawn"].colors["love"]` |

- `use()` never sets the backend. `apply_style()` forced Agg.
- Importing the package no longer registers styles or changes rcParams.
- The themes set `savefig.dpi: 300` instead of `figure.dpi: 300`. Saved files
  keep their resolution. Figures on screen and in notebooks use matplotlib's
  100 dpi, and `fig.dpi` reads 100 unless you pass `dpi=`.
- A figure's own dpi no longer sets the saved resolution. `plt.figure(dpi=150)`
  used to save at 150 dpi and now saves at 300. Pass `dpi=` to `save_figure`
  to change it.
- `save_figure` keeps dots in the stem: `x.curve` gives `x.curve.svg` and
  `x.curve.png`. It used to write `x.svg` and `x.png`.
- Removed `template.mplstyle`, the generated `.mplstyle` files and the
  rose-pine-bloom step. Palettes are TOML files now.
- Needs Python 3.11 and matplotlib 3.11.

### Added

- Themes `plain`, `plain-dark`, `lilaq`, `lilaq-moon` and `pgl`, next to the
  three Rosé Pine themes.
- `use(theme, *, palette=None, rc=None)`, `context(...)` and `rc_params(...)`.
  Any look takes any palette, and `rc` overrides any rcParam.
- `PALETTES`, with each palette's colors as hex, and `THEMES`.
- `zero_line(ax, axis="y")` draws a bold line at zero, for values that change
  sign.
- `fit_legend(fig)` grows the figure so legends outside the axes keep the
  axes at their size without the legends.
- `label_points(..., offsets=[(dx, dy), ...])` places labels at fixed offsets
  in points, without adjustText. `leader=False` drops the leader lines.
- `save_figure(..., formats=("pdf", "png"))` picks the formats to write.
- `save_figure` writes SVG and PDF files without a creation date. The themes
  fix `svg.hashsalt`. Reruns write the same bytes.

### Changed

- As before, no theme sets `pdf.fonttype`, so PDFs use matplotlib's Type 3 fonts.
  `rc={"pdf.fonttype": 42}` gives TrueType. The default fonts are CFF, and with
  them it writes a PDF that breaks the spec.
- `despine` hides top and right tick marks, so it works on looks that mirror
  ticks. On a categorical axis it hides minor ticks too.
- `despine` leaves lines without data clipped, such as the flier line of a
  boxplot with no outliers. Unclipped, it pulled constrained layout to the
  figure corner.
- `label_points` runs a fixed 1000 adjustText iterations instead of adjustText's
  1 s time limit. The same figure with the same fonts now gets the same labels
  on any machine. Markers push labels away twice as hard as adjustText's
  default.
- `label_points` draws each label in a rounded box with the legend frame's
  face. The box outline and the leader line to the marker share one stroke
  in the axes edge color. adjustText keeps the boxes apart and off the
  markers. `bbox=None` gives bare labels.
- `label_points` keeps labels off the axes edge by the legend's gap to it,
  `legend.borderaxespad`. adjustText alone let boxes touch the frame.
- Title, legend label, legend face and `savefig` face colors now inherit from
  the palette's root colors instead of repeating them. 2D Rosé Pine figures
  render pixel-identical at the same save dpi.
- 3D panes take the background color instead of matplotlib's translucent grey.

### Fixed

- `despine` raised `TypeError` on Python 3.11 with numpy 2.3 or later.
- `despine` keeps clipping on when a log axis leaves out values at or below 0,
  such as the base of each bar. Unclipped, log bar charts collapsed constrained
  layout and lost tick labels.
- `despine` unclips every panel of shared axes, such as seaborn facets. Only
  the first panel used to draw edge markers whole. Explicit limits that hold
  all the data now unclip too.
- `despine` picks ticks for the axes size after layout. It picked them before
  layout, so an axes that layout shrank, such as one beside long category
  names, kept too many ticks and their labels overlapped. Axes that layout
  resizes can get a different tick step.
- `despine` fixes the limits of a categorical axis. A twin drawn after
  `despine` refitted them with its own margins and moved the bars off the
  spine.
- `despine` no longer offsets a categorical axis. Its labels sat 10 pt farther
  from the bars or cells than the tick padding.
- `despine` keeps styling set on tick labels, such as rotation. Moving the
  spines used to reset rotated labels to horizontal. Long category names then
  overlapped.
