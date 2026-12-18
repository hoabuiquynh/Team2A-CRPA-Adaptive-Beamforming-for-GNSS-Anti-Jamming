import json
from pathlib import Path

import numpy as np


def save_scenario(
    inference,
    ground_truth,
    metadata,
    output_root="data/baseline",
):
    waveform = metadata["waveform"].upper()
    scenario_id = int(metadata["scenario_id"])
    filename = f"scenario_{scenario_id:04d}"

    base_path = Path(output_root) / waveform

    inference_path = base_path / "inference"
    ground_truth_path = base_path / "ground_truth"
    metadata_path = base_path / "metadata"

    inference_path.mkdir(parents=True, exist_ok=True)
    ground_truth_path.mkdir(parents=True, exist_ok=True)
    metadata_path.mkdir(parents=True, exist_ok=True)

    np.savez_compressed(
        inference_path / f"{filename}.npz",
        **inference,
    )

    np.savez_compressed(
        ground_truth_path / f"{filename}.npz",
        **ground_truth,
    )

    with open(metadata_path / f"{filename}.json", "w") as file:
        json.dump(metadata, file, indent=4)