import json
from pathlib import Path

import numpy as np

JNR_TOLERANCE_DB = 0.25


def validate_scenario(base_path, waveform, scenario_id):
    name = f"scenario_{scenario_id:04d}"
    folder = Path(base_path) / waveform.upper()
    with np.load(folder / "inference" / f"{name}.npz") as inference, np.load(folder / "ground_truth" / f"{name}.npz") as truth:
        x_d = truth["X_D"] if "X_D" in truth.files else 0
        assert np.array_equal(inference["X"], truth["X_J"] + truth["X_N"] + x_d), "X != X_J + X_N + X_D"
        measured = 10 * np.log10(np.mean(np.abs(truth["s_J"]) ** 2) / np.mean(np.abs(truth["X_N"]) ** 2))
    target = float(json.loads((folder / "metadata" / f"{name}.json").read_text())["jnr_db"])
    assert abs(measured - target) <= JNR_TOLERANCE_DB, f"JNR mismatch: {measured:.2f} vs {target:.2f}"
    return measured, target


def validate_dataset(base_path):
    total = 0
    for waveform in ["CW", "CHIRP", "COMPOSITE"]:
        for file in sorted((Path(base_path) / waveform / "metadata").glob("scenario_*.json")):
            validate_scenario(base_path, waveform, int(file.stem.split("_")[-1]))
            total += 1
    return total