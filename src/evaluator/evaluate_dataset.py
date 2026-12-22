import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluator import report

WAVEFORMS = ["CW", "CHIRP", "COMPOSITE"]
METRICS = ["jammer_suppression_db", "input_inr_db", "output_inr_db", "inr_improvement_db", "null_depth_db",
           "noise_output_power", "output_sinr_db", "sinr_improvement_db", "look_gain_db"]
POWERS = ["jammer_input_power", "jammer_output_power", "noise_input_power"]


def evaluate_dataset(data_root):
    rows = []
    for waveform in WAVEFORMS:
        for path in sorted((Path(data_root) / waveform / "inference").glob("*.npz")):
            inf, gt, meta = report.load_scenario(data_root, waveform, path.stem)
            for name, run in report.run_algorithms(inf).items():
                m = report.evaluate(inf, gt, run["w"])
                rows.append({"waveform": waveform, "scenario": path.stem, "jnr_db": int(meta["jnr_db"]), "algorithm": name, "theta_j": float(gt["theta_J"]),
                             **{k: float(m[k]) for k in METRICS + POWERS}, "diagonal_loading": run["loading"],
                             "status": "PASS" if m["output_inr_db"] <= 0 else "FAIL"})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="advanced", choices=["advanced", "baseline"])
    parser.add_argument("--artifacts", type=int, default=1, help="số kịch bản mỗi dạng sóng được xuất 8 hình + evaluation.json")
    args = parser.parse_args()

    root = Path("reports/algorithm_comparison" + ("" if args.dataset == "advanced" else "_baseline"))
    root.mkdir(parents=True, exist_ok=True)
    df = evaluate_dataset(Path("data") / args.dataset)
    df.to_csv(root / "scenario_results.csv", index=False)
    summary = {n: {k: float(d[k].mean()) if d[k].notna().any() else None for k in METRICS} for n, d in df.groupby("algorithm")}
    (root / "summary.json").write_text(json.dumps(summary, indent=4))
    report.summary_figure(df, root / "summary.png")
    text = report.format_report(df, args.dataset, METRICS)
    (root / "console_output.txt").write_text(text)
    print(text)
    for waveform in WAVEFORMS:
        for scenario in sorted(df[df.waveform == waveform].scenario.unique())[: args.artifacts]:
            report.scenario_artifacts(args.dataset, waveform, scenario)

    by_jnr = (
        df.groupby(["jnr_db", "algorithm"])[METRICS]
        .mean()
        .reset_index()
    )

    by_jnr.to_csv(root / "summary_by_jnr.csv", index=False)
    print("\nSummary by JNR:")
    print(by_jnr.to_string(index=False, float_format=lambda x: f"{x:.3f}"))        