# Copyright (c) 2026 Martial Systems LLC
"""Two figures: holdout hydrograph, then yesterday vs rain-sum vs Ridge RMSE."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from rainstage.claims import require_clean
from rainstage.config import (
    CREST_STAGE_FT,
    FIXTURE_RMSE_SUBTITLE,
    FLOOD_STAGE_FT,
    GAGE_ID,
    LIVE_RMSE_SUBTITLE,
    MAX_FIGURES,
)
from rainstage.errors import FigureCapError


def _cap(n: int) -> None:
    if n > MAX_FIGURES:
        raise FigureCapError(f"this tree stops at {MAX_FIGURES} figures")


def _fmt_ft(v: float) -> str:
    return f"{float(v):.2f}"


def write_hydrograph(dest: Path, *, fit: dict[str, Any], title: str, subtitle: str) -> Path:
    require_clean(title, source="fig1_title")
    require_clean(subtitle, source="fig1_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    ho = fit["holdout"]
    d_raw = np.asarray(ho["dates"]).astype("datetime64[D]")
    y_obs = np.asarray(ho["observed_ft"], dtype=float)
    y_pers = np.asarray(ho["persistence_ft"], dtype=float)
    y_a = np.asarray(ho["model_a_ft"], dtype=float)
    from datetime import datetime

    dates = np.array([datetime.strptime(str(x)[:10], "%Y-%m-%d") for x in d_raw])
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    cuts = [0]
    if d_raw.size > 1:
        cuts.extend(list(np.where(np.diff(d_raw) > np.timedelta64(1, "D"))[0] + 1))
    cuts.append(len(dates))
    for j, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
        lab = j == 0
        ax.plot(dates[a:b], y_obs[a:b], color="#222222", lw=1.6, label="observed stage" if lab else None)
        ax.plot(dates[a:b], y_pers[a:b], color="#7a7a7a", lw=1.0, ls="--", label="persistence" if lab else None)
        ax.plot(dates[a:b], y_a[a:b], color="#1b6ca8", lw=1.3, label="Ridge" if lab else None)
    ax.axhline(FLOOD_STAGE_FT, color="#b36b00", lw=0.9, ls=":", label=f"{FLOOD_STAGE_FT:.2f} ft flood stage")
    ax.axhline(CREST_STAGE_FT, color="#9b1b30", lw=0.9, ls=":", label=f"{CREST_STAGE_FT:.2f} ft 2026-08-15")
    ax.axvspan(
        np.datetime64("2026-08-01").astype(object),
        np.datetime64("2026-08-20").astype(object),
        color="#9b1b30",
        alpha=0.08,
        label="August 2026",
    )
    ax.set_ylabel("gage height (ft)")
    ax.set_title(title, fontsize=10)
    ax.legend(loc="upper left", fontsize=7, frameon=False, ncol=2)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    fig.text(0.5, 0.02, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.16, top=0.88, left=0.10, right=0.98)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=130)
    plt.close(fig)
    return dest


def write_rmse_bars(dest: Path, *, fit: dict[str, Any], title: str, subtitle: str) -> Path:
    require_clean(title, source="fig2_title")
    require_clean(subtitle, source="fig2_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    skill = fit["skill"]
    labels = ["yesterday", "rain-sum + Q_lag", "Ridge"]
    vals = [
        float(skill["persistence"]["rmse_ft"]),
        float(skill["baseline"]["rmse_ft"]),
        float(skill["model_a"]["rmse_ft"]),
    ]
    colors = ["#7a7a7a", "#b36b00", "#1b6ca8"]
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    bars = ax.bar(range(len(vals)), vals, color=colors)
    ax.bar_label(bars, labels=[_fmt_ft(v) for v in vals], fontsize=8, padding=2)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("RMSE (ft)")
    ax.set_ylim(0, max(vals) * 1.22)
    ax.set_title(title, fontsize=10)
    fig.text(0.5, 0.03, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.16, top=0.88, left=0.14, right=0.98)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=130)
    plt.close(fig)
    return dest


def write_attribution(dest: Path, *, fit: dict[str, Any], title: str, subtitle: str) -> Path:
    require_clean(title, source="fig2_title")
    require_clean(subtitle, source="fig2_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    grid = np.asarray(fit["attribution"]["grid"], dtype=float)
    fig, ax = plt.subplots(figsize=(6.4, 5.4))
    im = ax.imshow(grid, origin="upper", cmap="YlOrRd")
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cb.set_label("mean |Ridge coef| (ft / mm)", fontsize=8)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=10)
    lines = [ln.strip() for ln in subtitle.split(".") if ln.strip()]
    if len(lines) >= 2:
        fig.text(0.5, 0.045, lines[0] + ".", ha="center", fontsize=8)
        fig.text(0.5, 0.018, ". ".join(lines[1:]) + ".", ha="center", fontsize=7.5)
        fig.subplots_adjust(bottom=0.12, top=0.90)
    else:
        fig.text(0.5, 0.03, subtitle, ha="center", fontsize=8)
        fig.subplots_adjust(bottom=0.10, top=0.90)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=130)
    plt.close(fig)
    return dest


def restamp_attribution_caption(path: Path, *, subtitle: str) -> Path:
    """Replace the footer on an existing attribution PNG. Does not re-fit."""
    require_clean(subtitle, source="fig2_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    img = np.asarray(plt.imread(path), dtype=float)
    if img.max() > 1.0:
        img = img / 255.0
    rgb = img[..., :3] if img.ndim == 3 else img
    ink = rgb.min(axis=2) if rgb.ndim == 3 else rgb
    rows = np.where(ink < 0.97)[0]
    cols = np.where(ink.min(axis=0) < 0.97)[0]
    r0, r1 = int(rows[0]), int(rows[-1]) + 1
    c0, c1 = int(cols[0]), int(cols[-1]) + 1
    # Drop the old footer line; keep title, grid, colorbar.
    r1 = r0 + int(0.90 * (r1 - r0))
    crop = img[max(0, r0 - 8) : r1, max(0, c0 - 8) : min(img.shape[1], c1 + 8)]
    fig, ax = plt.subplots(figsize=(6.4, 5.5))
    ax.imshow(crop)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("")
    for spine in ax.spines.values():
        spine.set_visible(False)
    lines = [ln.strip() for ln in subtitle.split(".") if ln.strip()]
    if len(lines) >= 2:
        fig.text(0.5, 0.045, lines[0] + ".", ha="center", fontsize=8)
        fig.text(0.5, 0.018, ". ".join(lines[1:]) + ".", ha="center", fontsize=7.5)
    else:
        fig.text(0.5, 0.03, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.12, top=0.99, left=0.01, right=0.99)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def restamp_hydrograph_caption(path: Path, *, subtitle: str) -> Path:
    """Replace the footer on an existing hydrograph PNG. Does not re-fit."""
    require_clean(subtitle, source="fig1_sub")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    img = np.asarray(plt.imread(path), dtype=float)
    if img.max() > 1.0:
        img = img / 255.0
    rgb = img[..., :3] if img.ndim == 3 else img
    ink = rgb.min(axis=2) if rgb.ndim == 3 else rgb
    rows = np.where(ink < 0.97)[0]
    cols = np.where(ink.min(axis=0) < 0.97)[0]
    r0, r1 = int(rows[0]), int(rows[-1]) + 1
    c0, c1 = int(cols[0]), int(cols[-1]) + 1
    r1 = r0 + int(0.93 * (r1 - r0))
    crop = img[max(0, r0 - 8) : r1, max(0, c0 - 8) : min(img.shape[1], c1 + 8)]
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.imshow(crop)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("")
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(0.5, 0.02, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.10, top=0.99, left=0.01, right=0.99)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def write_two(log_dir: Path, *, fit: dict[str, Any], live: bool = False) -> list[Path]:
    log_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    if fit.get("holdout"):
        paths.append(
            write_hydrograph(
                log_dir / "hydrograph.png",
                fit=fit,
                title=f"{GAGE_ID} holdout hydrograph: rain-to-stage nowcast",
                subtitle="Observed, persistence, Ridge. Lines at 11.00 ft and 21.18 ft. August 2026 shaded.",
            )
        )
    paths.append(
        write_rmse_bars(
            log_dir / "rmse_bars.png",
            fit=fit,
            title=f"{GAGE_ID} holdout RMSE: yesterday vs rain models",
            subtitle=LIVE_RMSE_SUBTITLE if live else FIXTURE_RMSE_SUBTITLE,
        )
    )
    _cap(len(paths))
    return paths
