import argparse
import csv
import json
from pathlib import Path

import numpy as np

from src.algorithm.baseline.beamformer import apply_beamformer as baseline
from src.algorithm.advanced.beamformer import apply_beamformer as advanced
from src.array.antenna_array import steering_vector
from src.evaluator.performance import evaluate_performance


def subspace_weights(X, positions, wavelength, min_projection_ratio=1e-3):
    X = np.asarray(X, dtype=np.complex128)
    R = X @ X.conj().T / X.shape[1]
    R = (R + R.conj().T) / 2

    eigenvalues, eigenvectors = np.linalg.eigh(R)
    u = eigenvectors[:, -1]
    u /= np.linalg.norm(u)

    P = np.eye(X.shape[0], dtype=np.complex128) - np.outer(u, u.conj())
    a0 = np.asarray(
        steering_vector(0, antenna_positions=positions, wavelength=wavelength),
        dtype=np.complex128,
    )

    denominator = float(np.real(np.vdot(a0, P @ a0)))
    projection_ratio = denominator / float(np.real(np.vdot(a0, a0)))

    if not np.isfinite(projection_ratio) or projection_ratio < min_projection_ratio:
        raise ValueError(f"Look direction overlaps jammer subspace (projection_ratio={projection_ratio:.3e})")

    w = (P @ a0) / denominator
    diagnostics = {
        "lambda_max": float(eigenvalues[-1]),
        "lambda_second": float(eigenvalues[-2]),
        "eigenvalue_ratio": float(eigenvalues[-1] / max(eigenvalues[-2], 1e-30)),
        "projection_ratio": float(projection_ratio),
        "weight_norm": float(np.linalg.norm(w)),
        "reference_response_error": float(abs(np.vdot(w, a0) - 1)),
        "jammer_subspace_residual": float(abs(np.vdot(w, u))),
    }
    return w, diagnostics


def load_scenario(folder, scenario_id):
    inf_path = folder / "inference" / f"{scenario_id}.npz"
    gt_path = folder / "ground_truth" / f"{scenario_id}.npz"

    with np.load(inf_path) as f:
        inf = {k: f[k] for k in f.files}
    with np.load(gt_path) as f:
        gt = {k: f[k] for k in f.files}

    return inf, gt, {}


def evaluate_one(w, inf, gt):
    return evaluate_performance(
        w,
        gt["X_J"],
        gt["X_N"],
        float(np.asarray(gt["theta_J"]).item()),
        inf["antenna_positions"],
        float(np.asarray(inf["wavelength"]).item()),
    )


def find_strong_scenarios(dataset_root, count):
    manifest_path = dataset_root / "manifest.json"

    if not manifest_path.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_path}")

    manifest = json.loads(manifest_path.read_text())
    records = manifest["scenarios"]

    candidates = []
    for meta in records:
        if str(meta.get("effect", "")).lower() != "strong":
            continue

        folder = dataset_root
        scenario_id = meta["file"]
        candidates.append((folder, scenario_id, meta))

    if not candidates:
        raise RuntimeError("No scenarios with effect='strong' found in manifest.")

    candidates.sort(key=lambda x: float(x[2].get("jnr_db", 0.0)))

    if len(candidates) <= count:
        return candidates

    indices = np.linspace(0, len(candidates) - 1, count, dtype=int)
    return [candidates[i] for i in indices]


def main():
    parser = argparse.ArgumentParser(
        description="B1 principle test for one-dimensional subspace jammer nulling."
    )
    parser.add_argument("--dataset", default="cross_testing/datasets/2B_challenge")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--out", default="cross_testing/results/subspace_b1")
    parser.add_argument("--min-projection-ratio", type=float, default=1e-3)
    args = parser.parse_args()

    root = Path(args.dataset)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    scenarios = find_strong_scenarios(root, args.count)

    rows = []
    for folder, scenario_id, meta in scenarios:
        inf, gt, loaded_meta = load_scenario(folder, scenario_id)
        X = inf["X"]
        positions = inf["antenna_positions"]
        wavelength = float(np.asarray(inf["wavelength"]).item())

        # All weights are calculated from inference X only.
        _, w_baseline = baseline(X, antenna_positions=positions, wavelength=wavelength)
        _, w_advanced, loading = advanced(X, positions, wavelength)

        row_base = {
            "scenario": scenario_id,
            "algorithm": "Baseline MVDR",
            "effect": meta.get("effect"),
            "jnr_db": meta.get("jnr_db"),
            "theta_j_gt_for_analysis_only": float(np.asarray(gt["theta_J"]).item()),
            "status": "OK",
        }
        row_adv = dict(row_base, algorithm="Advanced Robust MVDR")
        row_snb = dict(row_base, algorithm="Subspace Nulling")

        for row, w in ((row_base, w_baseline), (row_adv, w_advanced)):
            m = evaluate_one(w, inf, gt)
            row.update({
                "output_inr_db": float(m["output_inr_db"]),
                "jammer_suppression_db": float(m["jammer_suppression_db"]),
                "noise_output_power": float(m["noise_output_power"]),
                "null_depth_db": float(m["null_depth_db"]),
                "weight_norm": float(m["weight_norm"]),
                "reference_response_error": float(abs(m["reference_response"] - 1)),
                "pass": bool(m["output_inr_db"] <= 0),
            })
        try:
            w_snb, diag = subspace_weights(
                X, positions, wavelength, args.min_projection_ratio
            )
            m = evaluate_one(w_snb, inf, gt)
            row_snb.update({
                "output_inr_db": float(m["output_inr_db"]),
                "jammer_suppression_db": float(m["jammer_suppression_db"]),
                "noise_output_power": float(m["noise_output_power"]),
                "null_depth_db": float(m["null_depth_db"]),
                "weight_norm": float(m["weight_norm"]),
                "reference_response_error": float(abs(m["reference_response"] - 1)),
                "pass": bool(m["output_inr_db"] <= 0),
                **diag,
            })
        except (ValueError, np.linalg.LinAlgError) as exc:
            row_snb.update({"status": "REJECTED", "reason": str(exc), "pass": False})

        row_adv["diagonal_loading"] = float(loading)
        rows.extend((row_base, row_adv, row_snb))

    csv_path = out_dir / "subspace_b1_results.csv"
    fieldnames = sorted({key for row in rows for key in row})
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    summary = {}
    for name in ("Baseline MVDR", "Advanced Robust MVDR", "Subspace Nulling"):
        group = [r for r in rows if r["algorithm"] == name]
        valid = [r for r in group if r.get("status", "OK") == "OK" and "output_inr_db" in r]
        summary[name] = {
            "scenarios": len(group),
            "valid": len(valid),
            "rejected": len(group) - len(valid),
            "passed": sum(bool(r.get("pass")) for r in valid),
            "pass_rate_pct": 100 * sum(bool(r.get("pass")) for r in valid) / len(valid) if valid else None,
            "mean_output_inr_db": float(np.mean([r["output_inr_db"] for r in valid])) if valid else None,
            "mean_jammer_suppression_db": float(np.mean([r["jammer_suppression_db"] for r in valid])) if valid else None,
            "mean_noise_output_power": float(np.mean([r["noise_output_power"] for r in valid])) if valid else None,
        }

    summary_path = out_dir / "subspace_b1_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print(f"\nDetailed results: {csv_path}")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
