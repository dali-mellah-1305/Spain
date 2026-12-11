"""Pitch visuals on the dataset’s shared StatsBomb 120×80 coordinates."""
from __future__ import annotations

from typing import Optional

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.colors import LinearSegmentedColormap
from mplsoccer import Pitch, VerticalPitch

from . import config as C

PITCH_LENGTH = 120
PITCH_WIDTH = 80

_TITLE_KW = dict(fontsize=12.5, fontweight="600", color=C.INK, family="sans-serif")
_NOTE_KW = dict(fontsize=9.5, color=C.INK_MUTED, family="sans-serif")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "figure.facecolor": C.SURFACE,
    "axes.facecolor": C.SURFACE,
    "savefig.facecolor": C.SURFACE,
})


def show(figure: plt.Figure) -> None:
    try:
        st.pyplot(figure, width="stretch")
    finally:
        plt.close(figure)


def _cmap(era: str) -> LinearSegmentedColormap:
    """One-hue ramp for the era, light (near zero) to dark."""
    return LinearSegmentedColormap.from_list(f"era_{era}", C.sequential_for(era))


def _pitch(vertical: bool = False, half: bool = False):
    # line_zorder=2 keeps the pitch markings visible *above* a heatmap (drawn at
    # zorder 1) while staying below the marks themselves (zorder 3+).
    kwargs = dict(pitch_type="statsbomb", pitch_color=C.SURFACE,
                  line_color=C.PITCH_LINE, linewidth=1.1, line_zorder=2,
                  goal_type="box", spot_scale=0.005, pad_top=2)
    if vertical:
        return VerticalPitch(half=half, **kwargs)
    return Pitch(**kwargs)


def _annotate(ax, title: str, note: str = "", color: Optional[str] = None) -> None:
    if title:
        ax.set_title(title, loc="left", pad=9,
                     **{**_TITLE_KW, **({"color": color} if color else {})})
    if note:
        ax.text(0, -0.035, note, transform=ax.transAxes, ha="left", va="top",
                **_NOTE_KW)


def _direction_arrow(pitch, ax, label: bool = True) -> None:
    """A single 'this way is forward' cue, below the pitch."""
    y = PITCH_WIDTH * 1.065
    pitch.arrows(PITCH_LENGTH * 0.40, y, PITCH_LENGTH * 0.60, y, ax=ax,
                 color=C.INK_MUTED, width=1.1, headwidth=5, headlength=5,
                 zorder=2, clip_on=False)
    if label:
        ax.text(PITCH_LENGTH / 2, PITCH_WIDTH * 1.115, "attacking direction",
                ha="center", va="top", clip_on=False, **_NOTE_KW)


def _no_data(message: str, figsize=(6, 4)) -> plt.Figure:
    """A labelled empty pitch — an explanation, not a blank rectangle."""
    pitch = _pitch()
    fig, ax = pitch.draw(figsize=figsize)
    ax.text(PITCH_LENGTH / 2, PITCH_WIDTH / 2, message, ha="center", va="center",
            fontsize=10.5, color=C.INK_MUTED, family="sans-serif",
            linespacing=1.5)
    fig.patch.set_facecolor(C.SURFACE)
    return fig


# --------------------------------------------------------------------------- #
# Shot maps
# --------------------------------------------------------------------------- #

def shot_maps_by_group(shots: pd.DataFrame, group_col: str, groups: list, *,
                       labels: Optional[dict] = None,
                       era_of: Optional[dict] = None,
                       figsize=(13.5, 5.2)) -> plt.Figure:
    """Small multiples — one attacking-half shot map per tournament or era.

    Small multiples rather than one pitch with four colours: the marks overlap
    heavily in the same central zone, and four hues on top of each other would
    be unreadable regardless of how well the palette separates.
    """
    present = [g for g in groups if g in set(shots[group_col].dropna())]
    if not present:
        return _no_data("No shots in this selection.", (8, 4))

    pitch = _pitch(vertical=True, half=True)
    fig, axes = pitch.draw(nrows=1, ncols=len(present), figsize=figsize)
    axes = np.atleast_1d(axes).ravel()
    fig.patch.set_facecolor(C.SURFACE)

    for ax, group in zip(axes, present):
        subset = shots[shots[group_col].eq(group)]
        era = (era_of or {}).get(group, group)
        color = C.era_color(era)
        sizes = 46 + subset["xg_model"] * 1350
        goals = subset["shot_outcome"].eq("goal")
        estimated = subset["xg_source"].eq("estimated_model")
        for mask, style in (
            (~goals & ~estimated, dict(facecolor="none", edgecolor=color)),
            (~goals & estimated, dict(facecolor="none", edgecolor=color, linestyle="--")),
            (goals & ~estimated, dict(facecolor=color, edgecolor=C.SURFACE)),
            (goals & estimated, dict(facecolor=color, edgecolor=C.INK, hatch="///",
                                      linestyle="--")),
        ):
            if mask.any():
                pitch.scatter(subset.loc[mask, "x"], subset.loc[mask, "y"],
                              s=sizes[mask], linewidth=1.3, alpha=0.85,
                              ax=ax, zorder=3, **style)
        note = (f"{len(subset)} shots · {goals.sum()} goals · "
                f"{subset['xg_model'].sum():.1f} model xG")
        if estimated.any():
            note += f" · {estimated.sum()} estimated only"
        ax.set_title((labels or {}).get(group, str(group)), loc="left", pad=8,
                     fontsize=11.5, fontweight="600", color=color,
                     family="sans-serif")
        ax.text(0, -0.03, note, transform=ax.transAxes, ha="left", va="top",
                **_NOTE_KW)
    fig.subplots_adjust(wspace=0.08)
    return fig


# --------------------------------------------------------------------------- #
# Heatmaps
# --------------------------------------------------------------------------- #

def event_heatmap(events: pd.DataFrame, *, era: str, title: str = "",
                  note: str = "", bins=(12, 8), figsize=(7.4, 5.0),
                  show_colorbar: bool = True) -> plt.Figure:
    """Event density, as a share of this selection's own events.

    Normalising to a share is what makes two eras comparable: Luis Enrique's
    matches contain far more passes in absolute terms, so a raw-count heatmap
    would be brighter everywhere and say nothing about where play happened.
    """
    if events.empty:
        return _no_data("No events in this selection.", figsize)

    pitch = _pitch()
    fig, ax = pitch.draw(figsize=figsize)
    fig.patch.set_facecolor(C.SURFACE)

    stats = pitch.bin_statistic(events["x"],
                                events["y"],
                                statistic="count", bins=bins)
    total = stats["statistic"].sum()
    if total:
        stats["statistic"] = stats["statistic"] / total * 100
    mesh = pitch.heatmap(stats, ax=ax, cmap=_cmap(era), edgecolors=C.SURFACE,
                         linewidth=1.2, zorder=1)

    if show_colorbar:
        cbar = fig.colorbar(mesh, ax=ax, shrink=0.72, pad=0.015, aspect=20)
        cbar.set_label("% of this selection's events", fontsize=9,
                       color=C.INK_MUTED)
        cbar.ax.tick_params(labelsize=8.5, colors=C.INK_MUTED, length=0)
        cbar.outline.set_visible(False)

    _direction_arrow(pitch, ax)
    _annotate(ax, title, note, color=C.era_color(era))
    return fig


def heatmap_pair(left: pd.DataFrame, right: pd.DataFrame, *,
                 left_title: str, right_title: str, left_era: str, right_era: str,
                 note: str = "", bins=(12, 8), figsize=(13.5, 4.8)) -> plt.Figure:
    """Two heatmaps side by side, each on its own era's hue ramp.

    Both are shares of their own selection, and both run 0→the same maximum
    taken across the pair, so a cell's darkness means the same thing on each.
    """
    pitch = _pitch()
    fig, axes = pitch.draw(nrows=1, ncols=2, figsize=figsize)
    axes = np.atleast_1d(axes).ravel()
    fig.patch.set_facecolor(C.SURFACE)

    stats = []
    for events in (left, right):
        if events.empty:
            stats.append(None)
            continue
        stat = pitch.bin_statistic(events["x"],
                                   events["y"],
                                   statistic="count", bins=bins)
        total = stat["statistic"].sum()
        if total:
            stat["statistic"] = stat["statistic"] / total * 100
        stats.append(stat)

    vmax = max((s["statistic"].max() for s in stats if s is not None), default=1)

    for ax, stat, title, era, events in zip(
            axes, stats, (left_title, right_title), (left_era, right_era),
            (left, right)):
        if stat is None:
            ax.text(PITCH_LENGTH / 2, PITCH_WIDTH / 2,
                    "No events for this era\nin the current selection",
                    ha="center", va="center", fontsize=10, color=C.INK_MUTED,
                    family="sans-serif", linespacing=1.5)
        else:
            pitch.heatmap(stat, ax=ax, cmap=_cmap(era), vmin=0, vmax=vmax,
                          edgecolors=C.SURFACE, linewidth=1.2, zorder=1)
        ax.set_title(title, loc="left", pad=8, fontsize=11.5, fontweight="600",
                     color=C.era_color(era), family="sans-serif")
        ax.text(0, -0.03, f"{len(events):,} events" if not events.empty else "—",
                transform=ax.transAxes, ha="left", va="top", **_NOTE_KW)
        _direction_arrow(pitch, ax, label=False)

    if note:
        fig.text(0.008, 0.012, note, ha="left", va="bottom", **_NOTE_KW)
    fig.subplots_adjust(wspace=0.07)
    return fig


# --------------------------------------------------------------------------- #
# Pass maps & networks
# --------------------------------------------------------------------------- #

def pass_map(passes: pd.DataFrame, *, era: str, title: str = "", note: str = "",
             max_arrows: int = 500, figsize=(7.4, 5.2),
             show_incomplete: bool = True) -> plt.Figure:
    """Pass arrows, start to end, on the common pitch.

    Capped at ``max_arrows`` by an even sample across the selection — beyond
    roughly 500 arrows the pitch turns into a solid block and the heatmap is the
    honest view instead. The cap is stated in the caption rather than applied
    silently.
    """
    if passes.empty:
        return _no_data("No passes in this selection.", figsize)

    pitch = _pitch()
    fig, ax = pitch.draw(figsize=figsize)
    fig.patch.set_facecolor(C.SURFACE)

    sampled = len(passes) > max_arrows
    sample = passes.iloc[np.linspace(0, len(passes) - 1, max_arrows, dtype=int)] if sampled else passes

    color = C.era_color(era)
    complete = sample[sample["outcome_success"]]
    incomplete = sample[~sample["outcome_success"]]

    if show_incomplete and not incomplete.empty:
        pitch.lines(incomplete["x"], incomplete["y"],
                    incomplete["end_x"],
                    incomplete["end_y"],
                    lw=1.1, color=C.INK_MUTED, alpha=0.3, ax=ax, zorder=2,
                    label=f"Incomplete · {len(incomplete)}")
    if not complete.empty:
        pitch.arrows(complete["x"], complete["y"],
                     complete["end_x"],
                     complete["end_y"],
                     width=1.5, headwidth=4.2, headlength=4.2, color=color,
                     alpha=0.55, ax=ax, zorder=3,
                     label=f"Complete · {len(complete)}")

    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=2,
              frameon=False, fontsize=8.8, labelcolor=C.INK_2)

    caption = note
    if sampled:
        caption = ((note + " · ") if note else "") + \
            f"showing an even sample of {len(sample)} of {len(passes):,} passes"
    _annotate(ax, title, caption, color=color)
    return fig


def entry_map(passes: pd.DataFrame, *, era: str, zone: str = "final_third",
              title: str = "", note: str = "", figsize=(7.4, 5.2)) -> plt.Figure:
    """Where the ball enters the final third or the box, drawn as end points.

    End points rather than full arrows: the question is *where* entries land,
    and an arrow from every origin would bury that under lines.
    """
    column = "into_box" if zone == "penalty_area" else "into_final_third"
    if passes.empty or column not in passes.columns:
        return _no_data("No entry passes in this selection.", figsize)
    entries = passes[passes[column]]
    if entries.empty:
        zone_name = "penalty area" if zone == "penalty_area" else "final third"
        return _no_data(f"No completed passes into the {zone_name}\n"
                        "in this selection.", figsize)

    pitch = _pitch()
    fig, ax = pitch.draw(figsize=figsize)
    fig.patch.set_facecolor(C.SURFACE)
    color = C.era_color(era)

    if zone != "penalty_area":
        boundary = PITCH_LENGTH * 2 / 3
        ax.axvline(boundary, color=C.AXIS, linestyle=(0, (4, 3)), linewidth=1.2,
                   zorder=2)
        ax.text(boundary + 1.0, 1.2, "final third", fontsize=9,
                color=C.INK_MUTED, va="top", family="sans-serif")

    pitch.lines(entries["x"], entries["y"],
                entries["end_x"], entries["end_y"],
                lw=1.1, color=color, alpha=0.2, ax=ax, zorder=2, comet=True)
    pitch.scatter(entries["end_x"], entries["end_y"],
                  s=32, color=color, edgecolors=C.SURFACE, linewidth=1, alpha=0.8,
                  ax=ax, zorder=3)

    _annotate(ax, title, note or f"{len(entries):,} completed entries", color=color)
    return fig


def progression_comparison(left: pd.DataFrame, right: pd.DataFrame, *,
                           left_title: str, right_title: str,
                           figsize=(13.5, 4.8)) -> plt.Figure:
    """Progressive-action origins for two eras, side by side."""
    return heatmap_pair(left, right, left_title=left_title, right_title=right_title,
                        left_era=C.ERAS[0], right_era=C.ERAS[1], bins=(10, 6),
                        note="Each panel is a share of that era's own progressive "
                             "actions, so the two are comparable despite different "
                             "volumes.",
                        figsize=figsize)
