import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluator.report import evaluate, run_algorithms

METRICS = [
    "jammer_suppression_db",
    "input_inr_db",
    "output_inr_db",
    "inr_improvement_db",
    "null_depth_db",
    "noise_output_power",
    "output_sinr_db",
    "sinr_improvement_db",
    "look_gain_db",
]

DATASETS = {
    "2B": Path("cross_testing/datasets/2B_challenge"),
    "2C": Path("cross_testing/datasets/2C_stress"),
}


def scalar(data, key, default=None):
    return data[key].item() if key in data else default


def waveform_name(jammer_type):
    return {
        "cw": "CW",
        "chirp": "CHIRP",
        "composite": "COMPOSITE",
        "combined": "COMPOSITE",
    }.get(jammer_type, str(jammer_type).upper())


def evaluate_team(team, data_root):
    rows = []

    for inf_path in sorted((data_root / "inference").glob("*.npz")):
        gt_path = data_root / "ground_truth" / inf_path.name

        with np.load(inf_path) as data:
            inf = {key: data[key] for key in data.files}

        with np.load(gt_path) as data:
            gt = {key: data[key] for key in data.files}

        jammer_type = str(scalar(gt, "jammer_type", "unknown"))
        effect = str(scalar(gt, "effect", "stress"))

        for name, result in run_algorithms(inf).items():
            metrics = evaluate(inf, gt, result["w"])
            rows.append({
                "dataset": team,
                "scenario": inf_path.stem,
                "scenario_id": int(scalar(gt, "scenario_id", -1)),
                "algorithm": name,
                "waveform": waveform_name(jammer_type),
                "jammer_type": jammer_type,
                "effect": effect,
                "jnr_db": float(scalar(gt, "jnr_db")),
                "theta_j": float(scalar(gt, "theta_J")),
                **{key: float(metrics[key]) for key in METRICS},
                "jammer_input_power": float(metrics["jammer_input_power"]),
                "jammer_output_power": float(metrics["jammer_output_power"]),
                "noise_input_power": float(metrics["noise_input_power"]),
                "noise_output_power": float(metrics["noise_output_power"]),
                "diagonal_loading": (
                    float(result["loading"])
                    if result["loading"] is not None else np.nan
                ),
                "status": (
                    "PASS" if metrics["output_inr_db"] <= 0 else "FAILED"
                ),
            })

    return pd.DataFrame(rows)


def summarize(df, group_columns):
    data = df.copy()
    data["passed"] = (data["status"] == "PASS").astype(int)
    data["failed"] = (data["status"] == "FAILED").astype(int)

    summary = (
        data.groupby(group_columns + ["algorithm"], dropna=False, observed=True)
        .agg(
            scenarios=("status", "size"),
            passed=("passed", "sum"),
            failed=("failed", "sum"),
            pass_rate_pct=("passed", lambda values: 100 * values.mean()),
            **{metric: (metric, "mean") for metric in METRICS},
        )
        .reset_index()
    )
    return summary


def run(team):
    data_root = DATASETS[team]
    output_root = Path("cross_testing/results") / team
    output_root.mkdir(parents=True, exist_ok=True)

    df = evaluate_team(team, data_root)
    df.to_csv(output_root / "scenario_results.csv", index=False)

    summarize(df, ["dataset"]).to_csv(
        output_root / "summary_by_algorithm.csv", index=False
    )
    summarize(df, ["dataset", "effect"]).to_csv(
        output_root / "summary_by_effect.csv", index=False
    )
    summarize(df, ["dataset", "waveform"]).to_csv(
        output_root / "summary_by_waveform.csv", index=False
    )

    df["jnr_range_db"] = pd.cut(
        df["jnr_db"],
        bins=np.arange(-10, 101, 10),
        right=False,
    )
    summarize(df, ["dataset", "jnr_range_db"]).to_csv(
        output_root / "summary_by_jnr_range.csv", index=False
    )

    summary = summarize(df, ["dataset"])
    (output_root / "summary.json").write_text(
        summary.to_json(orient="records", indent=2)
    )

    print(f"\n===== TEAM {team} =====")
    print(
        summary[
            ["algorithm", "scenarios", "passed", "failed", "pass_rate_pct",
             "output_inr_db", "jammer_suppression_db", "noise_output_power"]
        ].to_string(index=False, float_format=lambda value: f"{value:.3f}")
    )
    print(f"Results: {output_root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--team", choices=["2B", "2C", "all"], default="all")
    args = parser.parse_args()

    teams = ["2B", "2C"] if args.team == "all" else [args.team]
    for team in teams:
        run(team)
