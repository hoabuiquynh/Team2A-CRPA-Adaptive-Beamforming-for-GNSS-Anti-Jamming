import json
from pathlib import Path

from src.website.export_simulation import export_scenario


DATA_ROOT = Path("data/advanced")
OUTPUT_ROOT = Path("assets/data/demo")
WAVEFORMS = ["CW", "CHIRP", "COMPOSITE"]
SCENARIOS_PER_WAVEFORM = 2


def export_dataset():
    manifest = {}

    for waveform in WAVEFORMS:
        scenarios = sorted(
            (DATA_ROOT / waveform / "metadata").glob("scenario_*.json")
        )[:SCENARIOS_PER_WAVEFORM]

        manifest[waveform] = [path.stem for path in scenarios]

        for scenario in manifest[waveform]:
            export_scenario(waveform, scenario, OUTPUT_ROOT)

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_ROOT / "manifest.json", "w") as file:
        json.dump(manifest, file, separators=(",", ":"))


if __name__ == "__main__":
    export_dataset()