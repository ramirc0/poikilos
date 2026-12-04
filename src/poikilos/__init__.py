"""Matplotlib themes and figure helpers."""

from . import colormaps as _colormaps  # noqa: F401  registers the chalk colormaps
from .helpers import (
    colorbar,
    despine,
    fit_legend,
    label_points,
    save_figure,
    trim_spines,
    zero_line,
)
from .themes import PALETTES, THEMES, context, rc_params, use

__all__ = [
    "PALETTES",
    "THEMES",
    "colorbar",
    "context",
    "despine",
    "fit_legend",
    "label_points",
    "rc_params",
    "save_figure",
    "trim_spines",
    "use",
    "zero_line",
]
