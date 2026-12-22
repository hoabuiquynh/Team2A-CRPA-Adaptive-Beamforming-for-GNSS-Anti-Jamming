import json
from pathlib import Path

import numpy as np

from src.algorithm.advanced.beamformer import apply_beamformer as advanced
from src.algorithm.baseline.beamformer import apply_beamformer as baseline
from src.evaluator.performance import evaluate_performance


NAMES = ("Baseline MVDR", "Advanced Robust MVDR")
COLORS = ("#1f77b4", "#2ca02c")
ANGLES = np.arange(0, 360, 0.1)
ARTIFACT_ROOT = Path("artifacts/scenarios")
ANTENNAS = [f"A{i + 1}" for i in range(4)]


def load_scenario(data_root, waveform, scenario):
    base = Path(data_root) / waveform

    with np.load(base / "inference" / f"{scenario}.npz") as d:
        inference = {k: d[k] for k in d.files}

    with np.load(base / "ground_truth" / f"{scenario}.npz") as g:
        truth = {k: g[k] for k in g.files}

    metadata = json.loads(
        (base / "metadata" / f"{scenario}.json").read_text()
    )

    return inference, truth, metadata


def run_algorithms(inf):
    X = inf["X"]
    positions = inf["antenna_positions"]
    wavelength = float(inf["wavelength"])

    y_b, w_b = baseline(
        X,
        antenna_positions=positions,
        wavelength=wavelength
    )

    y_a, w_a, loading = advanced(
        X,
        positions,
        wavelength
    )

    return {
        NAMES[0]: {
            "w": w_b,
            "y": y_b,
            "loading": None
        },
        NAMES[1]: {
            "w": w_a,
            "y": y_a,
            "loading": float(loading)
        }
    }


def evaluate(inf, gt, w):
    return evaluate_performance(
        w,
        gt["X_J"],
        gt["X_N"],
        float(gt["theta_J"]),
        inf["antenna_positions"],
        float(inf["wavelength"]),
        X_D=gt.get("X_D")
    )


# --------------------------------------------------
# Visualization API compatibility wrappers
# --------------------------------------------------

def scenario_artifacts(dataset, waveform, scenario):
    from src.visualization.visualization import scenario_artifacts as draw

    return draw(dataset, waveform, scenario)


def spectrum_db(x):
    from src.visualization.visualization import spectrum_db as draw

    return draw(x)


def pattern_db(w, positions, wavelength):
    from src.visualization.visualization import pattern_db as draw

    return draw(w, positions, wavelength)


def summary_figure(df, path):
    from src.visualization.visualization import summary_figure as draw

    return draw(df, path)


def save(fig, path):
    from src.visualization.visualization import save as draw

    return draw(fig, path)


# --------------------------------------------------
# Report formatting
# --------------------------------------------------

def format_report(df, dataset, metrics):
    line = "-" * 100
    fmt = dict(
        index=False,
        float_format=lambda v: f"{v:.4g}"
    )

    text = [
        line,
        "CRPA Adaptive Beamforming for GNSS Anti-Jamming - Evaluation",
        (
            f"Dataset: {dataset} | Scenarios: {len(df) // 2} "
            "| M = 4 | K = 1024 | fs = 1 MHz "
            "| f_RF = 1575.42 MHz | Reference direction: 0 deg"
        ),
        "Evaluation weights: w_eval = w / ||w||_2",
        line
    ]

    for name in NAMES:
        d = df[df.algorithm == name]

        text += [
            f"\n[{name}]",
            "1. Power table (linear)",
            d[
                [
                    "waveform",
                    "scenario",
                    "theta_j",
                    "jammer_input_power",
                    "noise_input_power",
                    "jammer_output_power",
                    "noise_output_power"
                ]
            ].head(10).to_string(**fmt),

            "\n2. Evaluation metrics",
            d[
                ["scenario", *metrics, "status"]
            ].head(10).to_string(**fmt),

            "\n3. Summary over all scenarios",
            d[metrics].agg(
                ["mean", "median", "min", "max"]
            ).T.to_string(float_format="{:.2f}".format),

            "\n4. Summary by jammer type (median)",
            d.groupby("waveform")[metrics].median().T.to_string(
                float_format="{:.2f}".format
            ),

            "\n5. Computational complexity: O(M^2 K + M^3 + G M), G = 360",

            (
                f"\n6. Status: PASS {(d.status == 'PASS').sum()} "
                f"/ FAILED {(d.status != 'PASS').sum()} "
                "(PASS: Output INR <= 0 dB)"
            )
        ]

    text += [
        "\nComparison (mean over all scenarios)",
        df.groupby("algorithm")[metrics].mean().T.to_string(
            float_format="{:.3f}".format
        ),
        line
    ]

    return "\n".join(text)