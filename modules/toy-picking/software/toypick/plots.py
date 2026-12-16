"""Evidence plots for a simulation batch (matplotlib, headless)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#1f2933"
MUTED = "#7b8794"
GRID = "#e4e7eb"
MODE_COLORS = {"grip": "#2f6fbd", "suction": "#2a9d8f", "magnet": "#c2410c", "combined": "#7c3aed"}
NOTE = "Simulated with guessed per-mode success rates. Not measured data."


def _style(ax, title):
    ax.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
    ax.tick_params(colors=INK)
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)


def _save(fig, out: Path, name: str):
    fig.text(0.01, 0.01, NOTE, fontsize=8, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out / name, dpi=130)
    plt.close(fig)


def tries(summary: dict, out: Path):
    fig, ax = plt.subplots(figsize=(6, 3.6))
    labels = ["1st try", "within 2", "within 3"]
    vals = [summary["first_try_rate"], summary["within_2_tries_rate"], summary["within_3_tries_rate"]]
    bars = ax.bar(labels, [v * 100 for v in vals], color="#2f6fbd", width=0.55)
    ax.axhline(90, color=MUTED, ls="--", lw=1)
    ax.text(2.3, 90.5, "target 90% in 2 tries", color=MUTED, fontsize=8, ha="right", va="bottom")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v * 100 + 1, f"{v:.0%}", ha="center", color=INK, fontsize=10)
    ax.set_ylim(0, 105)
    ax.set_ylabel("% of attempted toys held", color=INK)
    _style(ax, f"Pick success by number of tries ({summary['runs']} runs)")
    _save(fig, out, "sim_tries.png")


def first_mode(summary: dict, out: Path):
    data = summary["first_mode_by_label"]
    labels = list(data)
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    bottom = [0.0] * len(labels)
    for mode, color in MODE_COLORS.items():
        vals = []
        for lab in labels:
            tot = sum(data[lab].values())
            vals.append(100 * data[lab].get(mode, 0) / tot)
        if any(vals):
            ax.bar(labels, vals, bottom=bottom, color=color, label=mode, width=0.6)
            bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_ylabel("% of first tries", color=INK)
    ax.legend(frameon=False, ncol=4, loc="upper left", bbox_to_anchor=(0, -0.12))
    plt.setp(ax.get_xticklabels(), rotation=20)
    _style(ax, "Mode chosen first, by toy type")
    _save(fig, out, "sim_first_mode.png")


def timeline(result, out: Path):
    order = ["IDLE", "PRECHECK", "SCAN", "DRIVE", "APPROACH", "ACQUIRE", "STOW", "EMPTY_BIN", "PAUSED",
             "RETURN", "DONE"]
    ys = {s: i for i, s in enumerate(order)}
    ts, ss = [], []
    for t, _src, _ev, dst in result.trace:
        if dst in ys:
            ts.append(t / 60)
            ss.append(ys[dst])
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.step(ts, ss, where="post", color="#2f6fbd", lw=1.2)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=8)
    ax.set_xlabel("minutes", color=INK)
    _style(ax, f"One cleanup run: state over time (seed {result.seed}, {result.picked}/{result.toys} toys)")
    _save(fig, out, "sim_timeline_run1.png")


def write_all(results, summary: dict, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    tries(summary, out)
    first_mode(summary, out)
    timeline(results[0], out)
