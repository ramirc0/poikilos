# The pgl look

Used by `pgl`. It follows the figures of the Programmable Genomics Laboratory,
the Schreiber lab, such as those in the ledidi paper. Those figures are
seaborn's `whitegrid` style with every spine removed.

## What the look sets

- Overpass at matplotlib's default sizes. The papers use Arial, the next font
  in the chain. Arimo follows it with Arial's metrics.
- No spines and no tick marks. The grid takes their place. Tick labels stay,
  7 pt from the data area.
- A dashed `#cccccc` grid on both axes, below the data.
- Text and tick labels in seaborn's `#262626`, and the eight-color cycle below.
- Legends without a frame.

The frame color is black although no spine draws. `zero_line`, colorbar
outlines and the leader lines of `label_points` use it. Colorbars keep their
tick marks, as in seaborn.

Do not call `despine` on this look. It turns the left and bottom spines back
on. `label_points` works on any look.

## The palette

The cycle, in order: blue `#3891e9`, yellow `#f5d547`, pink `#ff7fb0`, cyan
`#66e1df`, red `#e45352`, green `#7bd07f`, purple `#b753b1`, orange `#fea548`.
Its closest pair is 11.8 apart in OKLab (x100) for normal vision, 7.0 under
deuteranopia and 8.2 under protanopia. On white, contrast runs from 1.45
(yellow) to 4.3 (purple), so draw thin lines at 1.5 pt or heavier and give
filled marks a darker edge when a light color must be read alone.

Three named colors extend the cycle and are not in it: `light_gray` `#a2a2a2`,
`dark_gray` `#555555` and `near_black` `#1e1b18`. Read them with
`pk.PALETTES["pgl"].colors["light_gray"]`. `light_gray` is for context and
"other", `dark_gray` for baselines and annotations, and `near_black` for text
that must be darker than the `#262626` default. Pick `light_gray` darker than
the `#cccccc` grid, or data drawn in it disappears into the grid. The frame
stays pure black.

### Dark mode

`pgl-dark` is the same look and cycle on warm black `#1e1b18`, with text in
`#e6e3df`, a `#3c3834` grid and a white frame. The cycle keeps its hexes,
and every color clears 3:1 there: purple is the lowest at 3.99, then red 4.62
and blue 5.22. The extended colors keep their names and hexes, and their roles
swap. `light_gray` (6.71:1) is the prominent gray for baselines and
annotations, `dark_gray` (2.30:1) recedes into context, and `near_white`
`#f5f2ee` replaces `near_black`. Write `pk.use("pgl-dark")`, or
`pk.use("pgl", palette="pgl-dark")`.

## Recipes

```python
ax.xaxis.grid(False)  # categorical x; seaborn's categorical plots already do this
pk.zero_line(ax)  # values change sign; axis="x" for x = 0
```

- **Categorical axes.** Bar charts and boxplots keep only the grid on the
  value axis. Call `ax.xaxis.grid(False)` for vertical bars and
  `ax.yaxis.grid(False)` for horizontal ones. seaborn's `barplot`, `boxplot`
  and other categorical plots do this already. Plain `ax.bar` does not.
- **Heatmaps.** Call `ax.grid(False)`, or the grid draws over the image.
- **Zero line.** When values change sign, `pk.zero_line(ax)` draws y = 0 in
  solid black at twice the grid width, 1.6 pt. Pass `axis="x"` for x = 0. The
  limits widen to include zero.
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

## Known differences

The look leaves out two habits of some lab figures. Add them per call:

- White gaps between histogram bars: `ax.hist(..., edgecolor="white")`.
- Boxplot fliers drawn as `x`: `ax.boxplot(..., flierprops={"marker": "x"})`.
