# The chalk look

Used by `chalk` and `chalk-dark`. It is seaborn's `whitegrid` style with a
bottom and a left axis line.

## What the look sets

- Overpass at matplotlib's default sizes. Arial is the next font
  in the chain. Arimo follows it with Arial's metrics.
- A bottom and a left axis line, 1 pt, and no top or right line. Ticks point
  outward only, 4 pt long and 1 pt wide, so they sit on the same side of the
  line as the tick labels.
- A dashed `#cccccc` grid on both axes, below the data, at matplotlib's default
  0.8 pt.
- Text and tick labels in seaborn's `#262626`, and the eight-color cycle below.
- A 0.75 pt outline around bars, histograms and scatter markers. Span highlights and
  filled bands (`axvspan`, `fill_between`, `stackplot`) get none: `trim_spines` takes the
  default outline off them. Pass `histtype="stepfilled"` to `ax.hist` so the outline follows the
  distribution's silhouette; the default `"bar"` outlines every bin. It is `#4c4c4c` on `chalk` and `#c0c0c0` on `chalk-dark`, which sits the same
  lightness distance from `#1e1b18` as `#4c4c4c` does from white. The pale cycle
  colors need it: yellow at the histogram's 0.7 opacity is 1.30:1 against white. The
  outline is 8.6:1 against white (9.4:1 for `#c0c0c0` against `#1e1b18`), and against the
  cycle colors `#4c4c4c` runs from 2.0:1 (purple) to 5.9:1 (yellow). Boxplot boxes
  already take the text color. `pk.use("chalk", outlines=False)` turns it off, and so do
  `context` and `rc_params`.
- Boxplot medians in the cycle's blue and means (the triangle) in its pink.
- Legends without a frame.

The frame color is black. The axis lines, `zero_line`, colorbar outlines and
the leader lines of `label_points` use it. Colorbars keep their tick marks, as
in seaborn.

Call `pk.trim_spines(ax)` after everything is drawn. It fits each continuous axis
to its data. The limits are the first and last tick, widened to hold all the data, the
line runs between the ticks, and the tick marks get round ends. An end tick is the tick nearest the data's edge
when that is within 15% of the spacing between ticks, and otherwise the first tick
beyond the edge, so the line does not end under a bar, a marker or a line. Each line
stands 8 pt off the plot area (`offset=8`; `offset=0` keeps it on the area), so the lines
do not meet at a corner and the grid ends at the end ticks. The gap clears the data where an
axis starts: the limit there is the end tick, with no room past zero and none for a
marker that fits in the gap. A line a filled shape rests on stays on the plot area: the x
line of a bar chart or a histogram sits at y = 0, and the y line of a horizontal bar chart
at x = 0. A bar rests on a line by its base, not its side, and a span rests on none. Bars on a log axis run off the scale and count as resting. Axes that share limits, and their twins, get one placement. Where the limits cut data off, such as a zoom, clipping stays on and the start keeps its room. At an end with no line offset from it, a line or a
point that falls exactly on zero keeps its tick at zero, and the
limit stands out 15% of a tick spacing past it. Markers have a size, so the limits
extend past every rendered scatter point or line marker until its edge is 15% of a tick
spacing from the edge of the axes, both ways; the ticks and the axis line stay where they
would be without markers. A filled shape that rests on zero (a bar, a
histogram, an area, an image, a `pcolormesh`, a `contourf`) sits on the axis line instead: its baseline is at zero and
so is the limit. An outline-only histogram (`histtype="step"`) is a line, so it keeps
the room. A categorical axis
(`categorical_x`, `categorical_y`, both for a heatmap) gets no line and no tick marks,
only its labels, and keeps its limits; the value axis beside it then has no room past
zero. `categorical_line=True` keeps the full-width line and the ticks. An axis with
limits set by hand keeps its limits. A twin axes (`twinx`) gets its own line and tick
marks on the right. The look alone gives
full-width lines and square tick ends.

Do not call `despine` on this look. It offsets the spines by 10 pt, on top of
`trim_spines`'s 8 pt, and refits the limits to the ticks. `label_points` works on any look.

## The palette

The cycle, in order: blue `#3891e9`, yellow `#f5d547`, pink `#ff7fb0`, cyan
`#66e1df`, red `#e45352`, green `#7bd07f`, purple `#b753b1`, orange `#fea548`.
Its closest pair is 11.8 apart in OKLab (x100) for normal vision, 7.0 under
deuteranopia and 8.2 under protanopia. On white, contrast runs from 1.45
(yellow) to 4.3 (purple), so draw thin lines at 1.5 pt or heavier and give
filled marks a darker edge when a light color must be read alone.

Three named colors extend the cycle and are not in it: `light_gray` `#a2a2a2`,
`dark_gray` `#555555` and `near_black` `#1e1b18`. Read them with
`pk.PALETTES["chalk"].colors["light_gray"]`. `light_gray` is for context and
"other", `dark_gray` for baselines and annotations, and `near_black` for text
that must be darker than the `#262626` default. Pick `light_gray` darker than
the `#cccccc` grid, or data drawn in it disappears into the grid. The frame
stays pure black.

### Dark mode

`chalk-dark` is the same look and cycle on warm black `#1e1b18`, with text in
`#e6e3df`, a `#3c3834` grid and a white frame. The cycle keeps its hexes,
and every color clears 3:1 there: purple is the lowest at 3.99, then red 4.62
and blue 5.22. The extended colors keep their names and hexes, and their roles
swap. `light_gray` (6.71:1) is the prominent gray for baselines and
annotations, `dark_gray` (2.30:1) recedes into context, and `near_white`
`#f5f2ee` replaces `near_black`. Write `pk.use("chalk-dark")`, or
`pk.use("chalk", palette="chalk-dark")`.

## Recipes

- **Outlines off.** `pk.use("chalk", outlines=False)`, or `pk.context("chalk", outlines=False)`
  for one figure. A single plot opts out with its own `edgecolor`, such as
  `ax.bar(x, h, edgecolor="none")`. Without them, light fills such as yellow and cyan fade
  into a white page.

```python
ax.xaxis.grid(False)  # categorical x; seaborn's categorical plots already do this
pk.zero_line(ax)  # values change sign; axis="x" for x = 0
pk.trim_spines(ax, categorical_x=True)  # call last
```

- **Categorical axes.** Bar charts and boxplots keep only the grid on the
  value axis. Call `ax.xaxis.grid(False)` for vertical bars and
  `ax.yaxis.grid(False)` for horizontal ones. seaborn's `barplot`, `boxplot`
  and other categorical plots do this already. Plain `ax.bar` does not. Pass
  `categorical_x=True` (or `categorical_y=True` for horizontal bars) to
  `trim_spines`: the categories then get no axis line and no tick marks, only
  their labels, and a bar baseline sits on the edge of the axes.
- **Heatmaps.** Call `ax.grid(False)`, or the grid draws over the image, and
  `pk.trim_spines(ax, categorical_x=True, categorical_y=True)`, which leaves the
  labels with no lines or ticks. Pick the colormap as below.
- **Zero line.** When values change sign, `pk.zero_line(ax)` draws y = 0 in
  solid black at twice the grid width, 1.6 pt. Pass `axis="x"` for x = 0. The
  limits widen to include zero, so call it before `trim_spines`.
- **Signed tick labels.** On a scale that runs from − to +, sign the positive
  labels too:

```python
from matplotlib.ticker import ScalarFormatter


class SignedFormatter(ScalarFormatter):
    def __call__(self, x, pos=None):
        text = super().__call__(x, pos)
        return f"+{text}" if x > 0 and text.strip("0.") else text


ax.xaxis.set_major_formatter(SignedFormatter())
```

It keeps matplotlib's formatting, so `+1.50` sits next to `−0.50`. A
`"{:+g}"` format would drop the trailing zeros. Zero stays unsigned.

## Colormaps

The look registers colormaps from the cycle. The theme picks the default, `chalk-blue`
on `chalk` and `chalk-blue-dark` on `chalk-dark`.

- **Strictly positive data:** `chalk-blue`, `chalk-yellow`, `chalk-pink`, `chalk-cyan`,
  `chalk-red`, `chalk-green`, `chalk-purple`, `chalk-orange`, in cycle order. A figure
  with several heatmaps gives them consecutive maps: the first blue, the second
  yellow, the third pink. Each map starts from a faint tint of its color, just visible
  against the background so the lowest value is not mistaken for missing data, fades
  the color in, then deepens it to a dark shade of the same hue (OKLCH lightness 0.40).
  Lightness changes evenly along the map: pale yellow reaches its own color early and
  spends most of the map deepening, and blue spends more of it fading in.
  On white that end has 8.7:1 to 10.1:1 contrast, where the palette color alone had
  1.45:1 (yellow) to 3.28:1 (blue).
- **On a dark background** use the `-dark` twins, `chalk-blue-dark` and so on. They
  fade in the same way but end in a pale tint of the hue instead (lightness 0.93),
  because deepening toward black would run back into the background. The end has
  13.7:1 to 14.3:1 contrast with `#1e1b18`.
- **Data centered on zero:** `chalk-diverging` runs the cycle's blue through a
  transparent middle to its pink. It serves both backgrounds. Center it with
  `vmin=-m, vmax=m`.

```python
suffix = ""  # "-dark" on chalk-dark
for ax, name in zip(axes, ["blue", "yellow", "pink"]):
    image = ax.imshow(data, cmap=f"chalk-{name}{suffix}")
    pk.colorbar(image, ax)
```

Draw a colorbar with `pk.colorbar(image, ax)`, not `fig.colorbar`. It has no outline,
and it is as tall as the heatmap. `fig.colorbar` is as tall as the box the layout gave
the axes, which is taller than a fixed-aspect image.

## Known differences

The look leaves out two habits of some whitegrid figures. Add them per call:

- White gaps between histogram bars: `ax.hist(..., edgecolor="white")`. The look outlines
  histograms instead (`histtype="stepfilled"` for the silhouette), so this replaces the
  outline for that plot.
- Boxplot fliers drawn as `x`: `ax.boxplot(..., flierprops={"marker": "x"})`.
