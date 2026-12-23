"""Redraw confusion matrix figure(s) from final_verified_metrics.json.

Standalone utility: fixes the clipped title on fig_confusion_matrix.png
without modifying or re-running heart_disease_project.ipynb or features.py.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


BASE_DIR = Path(__file__).resolve().parent
METRICS_PATH = BASE_DIR / "outputs" / "verified" / "final_verified_metrics.json"
FIGURES_ROOT = BASE_DIR / "outputs" / "verified" / "figures"


def draw_confusion_matrix(mode: str, entry: dict) -> Path:
    """Render and save a clean confusion matrix PNG using verified JSON counts."""
    m = entry["metrics_calibrated_youden"]
    model_name = entry["winning_model_name"]

    tn = int(m["tn"])
    fp = int(m["fp"])
    fn = int(m["fn"])
    tp = int(m["tp"])
    tau = float(m["threshold"])
    recall = float(m["recall"])
    precision = float(m["precision"])
    total = tn + fp + fn + tp

    # Cross-check exported metrics against raw counts
    assert abs((tp / (tp + fn)) - recall) <= 0.0001, f"{mode}: recall mismatch"
    assert abs((tp / (tp + fp)) - precision) <= 0.0001, f"{mode}: precision mismatch"
    assert total == int(entry["test_n"]), f"{mode}: total count mismatch"

    cm = np.array([[tn, fp], [fn, tp]], dtype=int)

    fig, ax = plt.subplots(figsize=(5.8, 4.9), dpi=300)
    im = ax.imshow(cm, cmap="Blues", aspect="equal")

    # Colorbar placed with extra clearance so tick labels never crowd the plot
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.05)
    cbar.ax.tick_params(labelsize=8.5)

    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["No HD", "HD"], fontsize=9.5)
    ax.set_yticklabels(["No HD", "HD"], fontsize=9.5)
    ax.set_xlabel("Predicted", fontsize=10, labelpad=6)
    ax.set_ylabel("Actual", fontsize=10, labelpad=6)

    threshold_color = cm.max() * 0.55
    for i in range(2):
        for j in range(2):
            val = cm[i, j]
            color = "white" if val > threshold_color else "#111111"
            ax.text(
                j,
                i,
                f"{val:,}",
                ha="center",
                va="center",
                color=color,
                fontsize=12.5,
                fontweight="bold",
            )

    # Two-line figure-level title centered over the whole canvas (avoids colorbar overlap)
    fig.suptitle(
        f"Confusion Matrix — {model_name} ({mode})\n"
        f"$\\tau$ = {tau:.4f} | Recall = {recall:.4f} | Precision = {precision:.4f}",
        fontsize=10.5,
        y=0.955,
        linespacing=1.35,
    )
    fig.subplots_adjust(left=0.14, right=0.88, bottom=0.13, top=0.80)

    out_path = FIGURES_ROOT / mode / "fig_confusion_matrix.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="white")
    plt.close(fig)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Redraw confusion matrix PNG with unclipped title.")
    parser.add_argument(
        "--mode",
        choices=["primary", "sensitivity", "both"],
        default="primary",
        help="Which figure(s) to redraw (default: primary).",
    )
    args = parser.parse_args()

    if not METRICS_PATH.exists():
        raise FileNotFoundError(f"Verified metrics file not found: {METRICS_PATH}")

    data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    modes = ["primary", "sensitivity"] if args.mode == "both" else [args.mode]

    for mode in modes:
        if mode not in data:
            raise KeyError(f"Mode '{mode}' not found in {METRICS_PATH}")
        out_path = draw_confusion_matrix(mode, data[mode])
        print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
