---
name: poikilos
description: Style matplotlib and seaborn figures with the poikilos package (themes plain, plain-dark, rose-pine, rose-pine-moon, rose-pine-dawn, lilaq, lilaq-moon, chalk, chalk-dark, zed) and its helpers despine, fit_legend, label_points, save_figure, trim_spines, colorbar and zero_line. Use whenever you create, edit, review or migrate any matplotlib or seaborn figure or plotting code, including spines, ticks, fonts, colors, DPI, legends, labelled scatter plots and figure export, even if the user never names poikilos. Also use when a project imports matplotlib_rosepine or a copied style.py with apply_style(), and when styling plotly figures, which take poikilos.plotly.template(theme).
---

# poikilos

Every figure uses a poikilos theme. A theme is a look (fonts, spines, ticks,
sizes) plus a palette (colors). The package also has seven helpers that
finish a figure: `colorbar`, `despine`, `fit_legend`, `label_points`,
`save_figure`, `trim_spines` and `zero_line`.

```bash
uv add "poikilos[labels] @ git+https://github.com/ramirc0/poikilos"
```

The `labels` extra pulls in adjustText for `label_points`. Needs Python 3.11 or
later and matplotlib 3.11 or later.

## Rules

1. **Apply a theme with `pk.use(theme)` before drawing.** Keep the theme the
   project already uses. Otherwise, call `pk.use()`, which applies `zed`. `use()`
   resets every style rcParam first, so it can run before or after importing
   pyplot. Anything set by hand before it is lost.
2. **Save with `pk.save_figure(fig, path)`.** It writes SVG and PNG side by
   side. Pass `formats=("pdf", "png")` when a venue wants PDF. Never set
   `savefig.format`. The SVG keeps text as text
   (`svg.fonttype: none`), and the PNG is for viewers without the fonts.
3. **Keep constrained layout.** The themes turn it on. Never call
   `tight_layout()`, which fights it.
4. **Do not style per script.** Style settings outside the theme (fonts,
   sizes, colors, tick and spine looks) go in `pk.use(theme, rc={...})`, so
   every figure in a project stays consistent and one line shows what
   deviates. If many scripts need the same override, change the theme in
   poikilos instead. Choices that depend on the data are fine per axes:
   legend placement (`ax.legend(loc="upper left")` when the data fills the
   default corner), `figsize`, limits, titles and labels.
   After a legend outside the axes (`fig.legend(loc="outside right upper")`),
   call `pk.fit_legend(fig)`. Without it, constrained layout takes the
   legend's room from the axes and a square plot turns into a rectangle. It
   grows the figure instead. Skip it when the venue fixes the figure width.
5. **Plain look: call `pk.despine(ax)` on every axes**, after everything on
   the figure is drawn. It is what makes the plain look: spines offset by
   10 pt and trimmed to the end ticks. See
   [references/plain.md](references/plain.md) for categorical axes.
6. **Label scatter points with `pk.label_points(ax, points, labels)`**, never
   with `ax.annotate` or `ax.text` per point. Call it last on the figure. For
   a layout that never moves, pass one `offsets=(dx, dy)` pair per label, in
   points, and check the PNG for collisions. With several
   labelled panels, finish every panel first (drawing, `despine`, titles,
   legends, suptitle), then call `label_points` once per panel.
7. **lilaq look: apply the tick and dot recipes** from
   [references/lilaq.md](references/lilaq.md).
8. **chalk look: never call `despine`; call `pk.trim_spines(ax)` last on every
   axes.** `despine` would offset the spines a second time and refit the limits. `trim_spines` fits
   each continuous axis to its data (end ticks within 15% of a tick spacing of its
   edge, or one beyond), stands each axis line 8 pt off the plot area (a bar's or a
   histogram's baseline line stays at zero), and rounds the tick ends. Pass
   `categorical_x=True` (or `categorical_y=True`) for a categorical axis, which
   gets no line and no tick marks, only labels; heatmaps pass both. Color heatmaps with the `chalk-*`
   colormaps: consecutive maps (blue, yellow, pink, ...) for positive data (the
   `-dark` twins on `chalk-dark`), `chalk-diverging` for data centered on zero, and
   `pk.colorbar(image, ax)` for the colorbar. Apply the categorical-axis,
   heatmap and zero-line recipes from
   [references/chalk.md](references/chalk.md).
9. **zed look: call `pk.despine(ax, offset=7.5)` on every axes**, and pass
   scatter colors with `c=` and `linewidths=0.25`. Apply the tick, label and
   box plot recipes from [references/zed.md](references/zed.md).

## Themes

| Theme | Look | Use for |
| --- | --- | --- |
| `plain` | plain | matplotlib colors (tab10) on white |
| `plain-dark` | plain | dark slides; tab10 on `#242424` |
| `rose-pine-dawn` | plain | Rosé Pine, light |
| `rose-pine`, `rose-pine-moon` | plain | Rosé Pine, dark |
| `lilaq` | lilaq | figures next to Typst documents that use lilaq |
| `lilaq-moon` | lilaq | lilaq's dark moon theme |
| `chalk` | chalk | pastel cycle on seaborn's whitegrid; trimmed axis lines, outward ticks, dashed grid |
| `chalk-dark` | chalk | the same cycle on warm black `#1e1b18`, for slides and notebooks |
| `zed` | zed | default; Illustrator artwork at 1:1; Helvetica Neue, inward ticks, CMYK swatches |

`palette=` mixes them: `pk.use("lilaq", palette="rose-pine-dawn")` is the lilaq
look in Rosé Pine Dawn colors.

## API

```python
import poikilos as pk

pk.use(theme="zed", *, palette=None, rc=None, outlines=True)      # apply globally
pk.context(theme="zed", *, palette=None, rc=None, outlines=True)  # with-block; restores rcParams on exit
pk.rc_params(theme="zed", palette=None, *, outlines=True)         # dict, applies nothing
pk.THEMES                                    # name -> (look, palette)
pk.PALETTES["rose-pine-dawn"].colors["love"] # palette colors as hex
pk.PALETTES["plain"].cycle                   # cycle colors, in order
pk.despine(ax, categorical_x=False, categorical_y=False, offset=10)
pk.fit_legend(fig)                           # grow fig so outside legends keep the axes size
pk.label_points(ax, points, labels, offsets=None, leader=True, **text_kwargs)
pk.save_figure(fig, path, formats=("svg", "png"), **savefig_kwargs)  # -> paths, in order
pk.trim_spines(ax, categorical_x=False, categorical_y=False, categorical_line=False, offset=8)  # chalk: fit each axis to its data, offset the lines, round the ticks
pk.colorbar(mappable, ax=None, width=0.045, pad=0.04)  # no outline, as tall as the heatmap
pk.zero_line(ax, axis="y", **line_kwargs)    # bold y = 0 line; "x" or "both"
```

Plotly figures take a template from the opt-in `poikilos.plotly` module, which
needs the `plotly` extra:

```python
from poikilos import plotly as pkp

fig = go.Figure(..., layout={"template": pkp.template("zed")})
```

Unknown theme or palette names raise `ValueError` with the valid names. A bad
key in `rc` raises `KeyError` before anything changes.

Take colors from `pk.PALETTES` rather than copying hex values. A palette's
`colors` holds its own names (Rosé Pine's `love`, `pine`, ...). Its roles
(`background`, `foreground`, `frame`, `ticks`, `grid`, `legend_edge`,
`median`, `mean`) and `cycle` are the colors the theme applies.

## Example

```python
import matplotlib.pyplot as plt
import poikilos as pk

pk.use()

fig, ax = plt.subplots()
ax.bar(df["condition"], df["value"], width=0.67)
ax.set_ylabel("expression")
pk.despine(ax, categorical_x=True, offset=7.5)
pk.save_figure(fig, "results/expression")

fig, ax = plt.subplots()
points = ax.scatter(df["x"], df["y"], linewidths=0.25)
ax.set(xlabel="x", ylabel="y", title="Cell lines")
pk.despine(ax, offset=7.5)
pk.label_points(ax, points, df["name"], fontsize=8)  # last: after despine and titles
pk.save_figure(fig, "results/labelled")
```

`save_figure` accepts the path with or without `.svg` or `.png`, so a Snakemake
rule can pass its declared SVG output. Other dots stay in the name.

For one figure in another theme, wrap it in `with pk.context("lilaq"):` and save
inside the block. matplotlib reads fonts when it draws and `savefig.dpi` when
it saves.

## Gotchas

- Themes set `savefig.dpi: 300` and leave `figure.dpi` at 100. Saved files are
  300 dpi. `fig.dpi` reads 100 unless you pass `dpi=`.
- Notebooks (Jupyter, marimo) draw a returned figure after the cell's code
  runs. A figure made in `pk.context()` then draws with the outer fonts.
  Call `pk.use()` in notebooks instead.
- zed and lilaq size figures for print, so a notebook shows them small. In
  Jupyter, pass `rc={"figure.dpi": 150}` to enlarge them on screen. Saved files
  keep `savefig.dpi`. marimo shows figures at 100 px per inch whatever
  `figure.dpi` is.
- poikilos never sets the backend. A batch script on a machine with a display
  may need `matplotlib.use("Agg")` before importing pyplot.
- seaborn: `sns.set_theme()` resets rcParams too. Call it before `pk.use()`, or
  not at all.
- Do not force `pdf.fonttype: 42` with the default fonts. They are CFF
  (`.otf`), and Type 42 is for TrueType. See [references/fonts.md](references/fonts.md).
- For a multi-page PDF of plots, collect the figures with
  `matplotlib.backends.backend_pdf.PdfPages`, one `pdf.savefig(fig)` per page,
  next to the per-figure `save_figure` call. Use Typst when the report needs
  text pages or tables.

## References

- [references/plain.md](references/plain.md): `despine` per plot type and why
  it beats `sns.despine(trim=True)`, plus `label_points` details. Read it when
  using the plain look.
- [references/lilaq.md](references/lilaq.md): what the lilaq look reproduces
  and the per-axes recipes. Read it when using `lilaq` or `lilaq-moon`.
- [references/chalk.md](references/chalk.md): what the chalk look sets, its
  per-axes recipes and signed tick labels. Read it when using `chalk`.
- [references/zed.md](references/zed.md): what the zed look sets, its
  per-axes recipes and known differences. Read it when using `zed`.
- [references/fonts.md](references/fonts.md): font chains, installing New
  Computer Modern, checking that a font resolves, PDF and SVG font output.
- [references/migration.md](references/migration.md): moving a project from
  `matplotlib_rosepine` or a copied `style.py` to poikilos.
