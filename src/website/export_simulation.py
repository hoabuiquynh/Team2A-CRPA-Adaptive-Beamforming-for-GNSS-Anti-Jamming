import argparse
import json
from pathlib import Path

import numpy as np

from src.evaluator import report

DATA_ROOT = Path("data/advanced")
KEYS = ["jammer_suppression_db", "input_inr_db", "output_inr_db", "inr_improvement_db", "null_depth_db",
        "jammer_input_power", "jammer_output_power", "noise_input_power", "noise_output_power", "weight_norm",
        "output_sinr_db", "sinr_improvement_db", "look_gain_db"]


def pairs(signal, indices):
    signal = np.asarray(signal)[indices]
    return np.column_stack((signal.real, signal.imag)).tolist()


def export_scenario(waveform, scenario, output_root):
    inf, gt, metadata = report.load_scenario(DATA_ROOT, waveform, scenario)
    X, positions, wavelength, fs = inf["X"], inf["antenna_positions"], float(inf["wavelength"]), float(inf["fs"])
    samples, bins = np.arange(0, X.shape[1], 4), np.arange(0, X.shape[1], 2)

    algorithms = {}
    for name, run in report.run_algorithms(inf).items():
        r = report.evaluate(inf, gt, run["w"])
        algorithms[name] = {
            "output": {"real_imag": pairs(run["y"], samples), "spectrum_db": report.spectrum_db(run["y"])[bins].tolist()},
            "weights": {"real_imag": pairs(run["w"], np.arange(len(run["w"]))), "norm": float(r["weight_norm"])},
            "diagonal_loading": run["loading"],
            "metrics": {k: None if np.isnan(r[k]) else float(r[k]) for k in KEYS},
            "reference_response": {"real": float(r["reference_response"].real), "imag": float(r["reference_response"].imag)},
            "beam_pattern": {"angles": r["angles"].tolist(), "before": r["beam_pattern_before"].tolist(), "after": r["beam_pattern_after"].tolist()},
        }

    frequencies = np.fft.fftshift(np.fft.fftfreq(X.shape[1], d=1 / fs))
    payload = {
        "metadata": metadata,
        "array": {"antenna_positions": positions.tolist(), "wavelength": wavelength, "num_antennas": int(X.shape[0])},
        "signal": {
            "fs": fs,
            "time_us": (samples / fs * 1e6).tolist(),
            "frequency_khz": (frequencies[bins] / 1e3).tolist(),
            "input_by_antenna": [{"real_imag": pairs(x, samples), "spectrum_db": report.spectrum_db(x)[bins].tolist()} for x in X],
        },
        "jammer_angle_deg": float(gt["theta_J"]),
        "algorithms": algorithms,
    }
    path = Path(output_root) / waveform / f"{scenario}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, separators=(",", ":")))
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--waveform", default="CW")
    parser.add_argument("--scenario", default="scenario_0011")
    parser.add_argument("--output", type=Path, default=Path("assets/data/demo"))
    args = parser.parse_args()
    export_scenario(args.waveform.upper(), args.scenario, args.output)