import json
from pathlib import Path

import numpy as np

JNR_TOLERANCE_DB = 0.25


def validate_scenario(base_path, waveform, scenario_id):
    name = f"scenario_{scenario_id:04d}"
    folder = Path(base_path) / waveform

    with np.load(folder / "inference" / f"{name}.npz") as inference, \
         np.load(folder / "ground_truth" / f"{name}.npz") as truth:

        X = inference["X"]
        X_J = truth["X_J"]
        X_N = truth["X_N"]
        s_J = truth["s_J"]

        if Path(base_path).name == "advanced":
            X_D = truth["X_D"]
        else:
            X_D = truth["X_D"] if "X_D" in truth.files else 0

        assert X.shape == (4, 1024)
        assert X.dtype == np.complex64
        assert X_J.shape == X_N.shape == X.shape
        assert X_J.dtype == X_N.dtype == np.complex64
        assert s_J.shape == (1024,)
        assert s_J.dtype == np.complex64

        if isinstance(X_D, np.ndarray):
            assert X_D.shape == X.shape
            assert X_D.dtype == np.complex64

        assert np.allclose(X, X_J + X_N + X_D)

        measured_jnr = 10 * np.log10(
            np.mean(np.abs(s_J) ** 2)
            / np.mean(np.abs(X_N) ** 2)
        )

    metadata = json.loads(
        (folder / "metadata" / f"{name}.json").read_text()
    )

    target_jnr = float(metadata["jnr_db"])
    assert abs(measured_jnr - target_jnr) <= JNR_TOLERANCE_DB

    return measured_jnr, target_jnr


def validate_dataset(base_path):
    base_path = Path(base_path)
    total = 0

    for waveform in ["CW", "CHIRP", "COMPOSITE"]:
        folder = base_path / waveform
        metadata_files = sorted(
            (folder / "metadata").glob("scenario_*.json")
        )

        inference_files = {
            f.stem for f in (folder / "inference").glob("scenario_*.npz")
        }
        truth_files = {
            f.stem for f in (folder / "ground_truth").glob("scenario_*.npz")
        }
        metadata_names = {f.stem for f in metadata_files}

        assert inference_files == truth_files == metadata_names

        for file in metadata_files:
            scenario_id = int(file.stem.split("_")[-1])
            validate_scenario(base_path, waveform, scenario_id)
            total += 1

    return total