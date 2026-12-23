#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
relabel_segments.py — Standalone K-Means Segment Relabeling Script
==================================================================
Fixes K-Means cluster labels so they reflect OBSERVED heart disease rate on
the TRAINING split (relative to overall training prevalence), NOT Option C
Risk_Score.

Rules:
  - Loads saved kmeans_model.pkl, kmeans_scaler.pkl, and saved train_idx
    from outputs/verified/splits/{mode}_split_indices.npz.
  - NO refitting. NEVER reads test rows.
  - Does NOT import or edit heart_disease_project.ipynb or features.py.
  - Computes each cluster's observed HeartDisease rate on TRAIN rows only:
      * rate < 0.5 * train_prev  -> "Low Risk"
      * rate > 2.0 * train_prev  -> "High Risk"
      * otherwise                -> "Average Risk A", "Average Risk B",
                                    "Average Risk C", ... in ascending rate order
  - Updates LABELS ONLY (never changes any numeric value, count, share, mean,
    or probability), matched strictly by cluster_id, in:
      * Machine Learning/outputs/verified/artifacts/primary/kmeans_metadata.json
      * Machine Learning/outputs/verified/artifacts/sensitivity/kmeans_metadata.json
      * backend/app/ml/kmeans_metadata.json
      * Machine Learning/outputs/verified/final_verified_metrics.json
      * backend/app/ml/final_verified_metrics.json
      * Machine Learning/outputs/verified/primary_final_kmeans_profiles.csv
      * Machine Learning/outputs/verified/sensitivity_final_kmeans_profiles.csv
  - Validates all cluster_ids, counts, train HD rates, and numeric invariance
    BEFORE writing a single file. Prints a before/after summary table.

Usage (from project root with .venv activated):
    python "Machine Learning/relabel_segments.py"
"""

from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import features as feat  # noqa: E402 (read-only import for CLUSTER_COLS & engineer_features)

DATA_CSV_PATH = SCRIPT_DIR / "data" / "heart_2020_cleaned.csv"
VERIFIED_DIR = SCRIPT_DIR / "outputs" / "verified"
BACKEND_ML_DIR = PROJECT_ROOT / "backend" / "app" / "ml"

NEW_RULE_TEXT = (
    "Observed TRAIN heart disease rate relative to overall TRAIN prevalence: "
    "<0.5x = 'Low Risk', >2.0x = 'High Risk', otherwise 'Average Risk A/B/C/...' "
    "in ascending order of train HD rate"
)

COUNT_TOL = 0
RATE_TOL = 0.0002  # rounding tolerance for stored 4-decimal train_hd_prevalence


def assign_labels_by_train_rate(
    cluster_rates: dict[int, float],
    train_prev: float,
) -> dict[int, str]:
    """
    Assign deterministic segment labels from observed TRAIN HD rates relative
    to overall TRAIN prevalence.
    """
    if train_prev <= 0.0:
        raise ValueError(f"Invalid overall train prevalence: {train_prev}")

    low_thr = 0.5 * train_prev
    high_thr = 2.0 * train_prev

    low_ids = sorted([cid for cid, r in cluster_rates.items() if r < low_thr], key=lambda c: (cluster_rates[c], c))
    high_ids = sorted([cid for cid, r in cluster_rates.items() if r > high_thr], key=lambda c: (cluster_rates[c], c))
    mid_ids = sorted(
        [cid for cid, r in cluster_rates.items() if low_thr <= r <= high_thr],
        key=lambda c: (cluster_rates[c], c),
    )

    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    new_labels: dict[int, str] = {}

    if len(low_ids) == 1:
        new_labels[low_ids[0]] = "Low Risk"
    else:
        for i, cid in enumerate(low_ids):
            new_labels[cid] = f"Low Risk {letters[i]}"

    for i, cid in enumerate(mid_ids):
        new_labels[cid] = f"Average Risk {letters[i]}"

    if len(high_ids) == 1:
        new_labels[high_ids[0]] = "High Risk"
    else:
        for i, cid in enumerate(high_ids):
            new_labels[cid] = f"High Risk {letters[i]}"

    if set(new_labels.keys()) != set(cluster_rates.keys()):
        raise RuntimeError("Internal error: not every cluster_id received a label.")
    return new_labels


def assert_numbers_unchanged(before, after, path_str: str = "root") -> None:
    """Recursively assert that NO numeric value changed anywhere in a JSON structure."""
    if isinstance(before, dict):
        if not isinstance(after, dict) or set(before.keys()) != set(after.keys()):
            raise AssertionError(f"JSON keys changed at {path_str}")
        for k in before:
            assert_numbers_unchanged(before[k], after[k], f"{path_str}.{k}")
    elif isinstance(before, list):
        if not isinstance(after, list) or len(before) != len(after):
            raise AssertionError(f"JSON list length changed at {path_str}")
        for idx, (b_item, a_item) in enumerate(zip(before, after)):
            assert_numbers_unchanged(b_item, a_item, f"{path_str}[{idx}]")
    elif isinstance(before, (int, float, bool)) or before is None:
        if type(before) is not type(after) or before != after:
            raise AssertionError(f"Non-label value changed at {path_str}: {before!r} != {after!r}")


def compute_train_cluster_stats(
    df_raw: pd.DataFrame,
    mode: str,
) -> tuple[float, dict[int, int], dict[int, float], list[str]]:
    """
    Compute observed HeartDisease counts & rates on SAVED TRAIN indices ONLY.
    Never accesses test_idx. Never refits K-Means or its scaler.
    """
    art_dir = VERIFIED_DIR / "artifacts" / mode
    split_npz = VERIFIED_DIR / "splits" / f"{mode}_split_indices.npz"

    for p in (
        art_dir / "kmeans_model.pkl",
        art_dir / "kmeans_scaler.pkl",
        art_dir / "kmeans_metadata.json",
        split_npz,
    ):
        if not p.exists():
            raise FileNotFoundError(f"[{mode}] Required file missing: {p}")

    if mode == "primary":
        df_use = df_raw.reset_index(drop=True)
    elif mode == "sensitivity":
        df_use = df_raw.drop_duplicates(subset=feat.RAW_ALL_COLS, keep="first").reset_index(drop=True)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    # Load ONLY train_idx (and val/test lengths purely for total-row sanity check — never read test rows!)
    with np.load(split_npz) as split_data:
        train_idx = np.asarray(split_data["train_idx"], dtype=np.int64)
        total_split_len = (
            len(split_data["train_idx"])
            + len(split_data["val_idx"])
            + len(split_data["test_idx"])
        )

    if total_split_len != len(df_use):
        raise ValueError(
            f"[{mode}] Split row count ({total_split_len:,}) does not match dataset ({len(df_use):,})."
        )

    df_train_raw = df_use.iloc[train_idx].reset_index(drop=True)
    df_train_eng = feat.engineer_features(df_train_raw)
    y_train = df_train_eng[feat.RAW_TARGET].to_numpy(dtype=int)

    km_meta = json.loads((art_dir / "kmeans_metadata.json").read_text(encoding="utf-8"))
    cluster_cols = list(km_meta.get("cluster_cols", feat.CLUSTER_COLS))
    km_scaler = joblib.load(art_dir / "kmeans_scaler.pkl")
    km_model = joblib.load(art_dir / "kmeans_model.pkl")

    # Transform & predict ONLY (no fitting!)
    X_train_cl = km_scaler.transform(df_train_eng[cluster_cols].to_numpy(dtype=float))
    train_clusters = km_model.predict(X_train_cl)

    expected_k = int(km_meta["n_clusters"])
    unique_cids = sorted(int(c) for c in np.unique(train_clusters))
    if len(unique_cids) != expected_k:
        raise AssertionError(
            f"[{mode}] Expected {expected_k} clusters on train, found {unique_cids}."
        )

    train_prev = float(y_train.mean())
    counts: dict[int, int] = {}
    rates: dict[int, float] = {}
    for cid in unique_cids:
        mask = train_clusters == cid
        counts[cid] = int(mask.sum())
        rates[cid] = float(y_train[mask].mean())

    return train_prev, counts, rates, cluster_cols


def update_kmeans_metadata_dict(
    meta: dict,
    new_labels: dict[int, str],
    mode_label: str,
    train_counts: dict[int, int] | None = None,
    train_rates: dict[int, float] | None = None,
) -> tuple[dict, dict[int, str]]:
    """Return a relabeled deep copy of kmeans_metadata.json and verify exact cluster match."""
    updated = copy.deepcopy(meta)
    old_map = {int(k): str(v) for k, v in meta["cluster_id_to_label"].items()}
    if set(old_map.keys()) != set(new_labels.keys()):
        raise AssertionError(
            f"[{mode_label}] cluster_id mismatch in cluster_id_to_label: "
            f"{sorted(old_map.keys())} vs {sorted(new_labels.keys())}"
        )

    # Validate train_profiles counts & HD rates match recomputed TRAIN stats exactly
    seen_train_ids: set[int] = set()
    for row in updated.get("train_profiles", []):
        cid = int(row["cluster_id"])
        if cid not in new_labels:
            raise AssertionError(f"[{mode_label}] Unknown cluster_id {cid} in train_profiles.")
        seen_train_ids.add(cid)
        if train_counts is not None and abs(int(row["train_n"]) - train_counts[cid]) > COUNT_TOL:
            raise AssertionError(
                f"[{mode_label}] train_n mismatch for cluster {cid}: "
                f"metadata={row['train_n']} vs recomputed={train_counts[cid]}"
            )
        if train_rates is not None and abs(float(row["train_hd_prevalence"]) - train_rates[cid]) > RATE_TOL:
            raise AssertionError(
                f"[{mode_label}] train_hd_prevalence mismatch for cluster {cid}: "
                f"metadata={row['train_hd_prevalence']} vs recomputed={train_rates[cid]:.6f}"
            )
        row["label"] = new_labels[cid]

    if seen_train_ids != set(new_labels.keys()):
        raise AssertionError(
            f"[{mode_label}] train_profiles missing cluster_ids: {sorted(set(new_labels.keys()) - seen_train_ids)}"
        )

    # Update val_cross_validation labels if present (same cluster_id match)
    if "val_cross_validation" in updated:
        seen_val_ids: set[int] = set()
        for row in updated["val_cross_validation"]:
            cid = int(row["cluster_id"])
            if cid not in new_labels:
                raise AssertionError(f"[{mode_label}] Unknown cluster_id {cid} in val_cross_validation.")
            seen_val_ids.add(cid)
            row["label"] = new_labels[cid]
        if seen_val_ids != set(new_labels.keys()):
            raise AssertionError(
                f"[{mode_label}] val_cross_validation missing cluster_ids: "
                f"{sorted(set(new_labels.keys()) - seen_val_ids)}"
            )

    # Update cluster_id_to_label keys ordered by ascending train HD rate (same keys, new values)
    updated["cluster_id_to_label"] = {str(k): new_labels[int(k)] for k in meta["cluster_id_to_label"].keys()}
    updated["label_ordering_rule"] = NEW_RULE_TEXT

    assert_numbers_unchanged(meta, updated, mode_label)
    return updated, old_map


def update_final_metrics_dict(
    metrics: dict,
    labels_by_mode: dict[str, dict[int, str]],
    file_label: str,
) -> dict:
    """Return a relabeled deep copy of final_verified_metrics.json (labels only)."""
    updated = copy.deepcopy(metrics)
    for mode, new_labels in labels_by_mode.items():
        if mode not in updated:
            continue
        profiles = updated[mode].get("kmeans_test_profiles")
        if profiles is None:
            raise AssertionError(f"[{file_label}] Missing kmeans_test_profiles under mode '{mode}'.")
        seen_ids: set[int] = set()
        for row in profiles:
            cid = int(row["cluster_id"])
            if cid not in new_labels:
                raise AssertionError(
                    f"[{file_label}:{mode}] Unknown cluster_id {cid} in kmeans_test_profiles."
                )
            seen_ids.add(cid)
            row["label"] = new_labels[cid]
        if seen_ids != set(new_labels.keys()):
            raise AssertionError(
                f"[{file_label}:{mode}] kmeans_test_profiles missing cluster_ids: "
                f"{sorted(set(new_labels.keys()) - seen_ids)}"
            )
    assert_numbers_unchanged(metrics, updated, file_label)
    return updated


def relabel_csv_text(csv_path: Path, new_labels: dict[int, str]) -> tuple[list[list[str]], list[str]]:
    """
    Read CSV via csv.reader so EVERY numeric cell string is preserved byte-for-byte.
    Replaces ONLY the 'label' column matched by 'cluster_id'.
    """
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        raise ValueError(f"Empty CSV: {csv_path}")

    header = rows[0]
    if "cluster_id" not in header or "label" not in header:
        raise ValueError(f"CSV {csv_path} missing 'cluster_id' or 'label' column: {header}")
    cid_idx = header.index("cluster_id")
    lbl_idx = header.index("label")

    out_rows = [header]
    seen_ids: set[int] = set()
    for r in rows[1:]:
        if not r:
            continue
        new_r = list(r)
        cid = int(new_r[cid_idx])
        if cid not in new_labels:
            raise AssertionError(f"[{csv_path.name}] Unknown cluster_id {cid}.")
        seen_ids.add(cid)
        new_r[lbl_idx] = new_labels[cid]
        # Verify every non-label cell is strictly identical
        for col_i, (b_val, a_val) in enumerate(zip(r, new_r)):
            if col_i != lbl_idx and b_val != a_val:
                raise AssertionError(f"[{csv_path.name}] Non-label column changed at index {col_i}.")
        out_rows.append(new_r)

    if seen_ids != set(new_labels.keys()):
        raise AssertionError(
            f"[{csv_path.name}] Missing cluster_ids: {sorted(set(new_labels.keys()) - seen_ids)}"
        )
    return out_rows, header


def main() -> None:
    print("=" * 84)
    print("K-MEANS SEGMENT RELABELING (OBSERVED TRAIN HD RATE VS TRAIN PREVALENCE)")
    print("=" * 84)
    print("Rules: <0.5x = 'Low Risk' | >2.0x = 'High Risk' | else 'Average Risk A/B/C...'")
    print("Constraint: NO refitting, NO test rows read, LABELS ONLY changed.")
    print("=" * 84)

    if not DATA_CSV_PATH.exists():
        raise FileNotFoundError(f"Raw CSV not found: {DATA_CSV_PATH}")
    df_raw = pd.read_csv(DATA_CSV_PATH)[feat.RAW_ALL_COLS].copy()

    # ── Phase A: Compute & validate ALL updates in memory first ───────────
    labels_by_mode: dict[str, dict[int, str]] = {}
    json_writes: list[tuple[Path, dict]] = []
    csv_writes: list[tuple[Path, list[list[str]]]] = []

    for mode in ("primary", "sensitivity"):
        meta_path = VERIFIED_DIR / "artifacts" / mode / "kmeans_metadata.json"
        if not meta_path.exists():
            raise FileNotFoundError(f"Missing metadata file: {meta_path}")

        train_prev, train_counts, train_rates, _ = compute_train_cluster_stats(df_raw, mode)
        new_labels = assign_labels_by_train_rate(train_rates, train_prev)
        labels_by_mode[mode] = new_labels

        meta_before = json.loads(meta_path.read_text(encoding="utf-8"))
        meta_after, old_map = update_kmeans_metadata_dict(
            meta_before, new_labels, f"{mode}/kmeans_metadata.json", train_counts, train_rates
        )
        json_writes.append((meta_path, meta_after))

        # Print before/after table for this mode (sorted ascending by train HD rate)
        print(f"\n[{mode.upper()}] Overall TRAIN HD prevalence = {train_prev*100:.4f}% "
              f"(0.5x = {0.5*train_prev*100:.4f}%, 2.0x = {2.0*train_prev*100:.4f}%)")
        print(f"  {'ID':>2}  {'Train N':>8}  {'Train HD%':>9}  {'Ratio':>6}  {'Old Label':<16}  {'New Label':<16}")
        print(f"  {'--':>2}  {'-------':>8}  {'---------':>9}  {'-----':>6}  {'---------':<16}  {'---------':<16}")
        for cid in sorted(train_rates.keys(), key=lambda c: (train_rates[c], c)):
            ratio = train_rates[cid] / train_prev
            print(
                f"  {cid:>2}  {train_counts[cid]:>8,}  {train_rates[cid]*100:>8.3f}%  "
                f"{ratio:>5.2f}x  {old_map[cid]:<16}  {new_labels[cid]:<16}"
            )

        # Stage CSV profile update
        csv_path = VERIFIED_DIR / f"{mode}_final_kmeans_profiles.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing CSV profile file: {csv_path}")
        csv_rows, _ = relabel_csv_text(csv_path, new_labels)
        csv_writes.append((csv_path, csv_rows))

    # Stage backend/app/ml/kmeans_metadata.json (must match primary exactly!)
    backend_km_path = BACKEND_ML_DIR / "kmeans_metadata.json"
    if backend_km_path.exists():
        b_meta_before = json.loads(backend_km_path.read_text(encoding="utf-8"))
        b_meta_after, _ = update_kmeans_metadata_dict(
            b_meta_before, labels_by_mode["primary"], "backend/app/ml/kmeans_metadata.json"
        )
        # Ensure backend metadata agrees with verified primary cluster stats too
        p_meta = json.loads((VERIFIED_DIR / "artifacts" / "primary" / "kmeans_metadata.json").read_text(encoding="utf-8"))
        p_counts = {int(r["cluster_id"]): int(r["train_n"]) for r in p_meta["train_profiles"]}
        b_counts = {int(r["cluster_id"]): int(r["train_n"]) for r in b_meta_before["train_profiles"]}
        if p_counts != b_counts:
            raise AssertionError(
                f"backend/app/ml/kmeans_metadata.json train_n {b_counts} does not match primary {p_counts}!"
            )
        json_writes.append((backend_km_path, b_meta_after))
    else:
        print(f"\nNOTE: {backend_km_path} not found — skipped.")

    # Stage every final_verified_metrics.json
    for metrics_path in (
        VERIFIED_DIR / "final_verified_metrics.json",
        BACKEND_ML_DIR / "final_verified_metrics.json",
    ):
        if metrics_path.exists():
            m_before = json.loads(metrics_path.read_text(encoding="utf-8"))
            m_after = update_final_metrics_dict(
                m_before, labels_by_mode, str(metrics_path.relative_to(PROJECT_ROOT))
            )
            json_writes.append((metrics_path, m_after))
        else:
            print(f"\nNOTE: {metrics_path} not found — skipped.")

    # ── Phase B: All checks passed -> write files ─────────────────────────
    print("\n" + "=" * 84)
    print("All validations passed. Writing updated files (labels only, numbers unchanged):")
    for jp, data in json_writes:
        jp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        print(f"  UPDATED: {jp.relative_to(PROJECT_ROOT)}")
    for cp, rows in csv_writes:
        with open(cp, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        print(f"  UPDATED: {cp.relative_to(PROJECT_ROOT)}")
    print("=" * 84)
    print("DONE. Verify backend/app/ml/ and outputs/verified/ now share the exact new labels.")


if __name__ == "__main__":
    main()
