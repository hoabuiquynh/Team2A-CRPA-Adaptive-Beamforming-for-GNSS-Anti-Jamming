# Usage Instructions

Run commands from the repository root.

## 1. Environment setup

Recommended Python version: 3.10–3.12.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2. Generate datasets

Generate the 8-scenario Baseline dataset:

```bash
python -m src.data_generator.generate_baseline
```

Generate the 1,000-scenario Advanced dataset:

```bash
python -m src.data_generator.generate_upgraded
```

The Baseline generator starts from the next available scenario ID, so rerunning it can append scenarios. The Advanced generator stops if the target folder already contains scenarios; back up or choose a different output directory before regenerating it.

## 3. Validate datasets

```bash
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/baseline'))"
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/advanced'))"
```

The function returns the number of validated scenarios. It checks the stored signal decomposition and measured JNR against metadata.

## 4. Run a beamforming algorithm manually

```python
import numpy as np
from src.algorithm.baseline.beamformer import apply_beamformer

path = "data/advanced/CW/inference/scenario_0249.npz"
with np.load(path, allow_pickle=False) as data:
    X = data["X"]
    positions = data["antenna_positions"]
    wavelength = float(data["wavelength"])

output, weights = apply_beamformer(
    X,
    antenna_positions=positions,
    wavelength=wavelength,
)
```

For Advanced Robust MVDR:

```python
from src.algorithm.advanced.beamformer import apply_beamformer

output, weights, loading = apply_beamformer(X, positions, wavelength)
```

The algorithm input consists of the received array data and array parameters. Do not pass ground truth or scenario metadata to the beamformer.

## 5. Evaluate a complete dataset

Advanced:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced
```

Baseline:

```bash
python -m src.evaluator.evaluate_dataset --dataset baseline
```

Optional artifact count:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced --artifacts 2
```

`--artifacts` controls how many scenarios per waveform receive the eight scenario plots and `evaluation.json`. The default is 1.

Outputs are written to `reports/algorithm_comparison/` or `reports/algorithm_comparison_baseline/`. Scenario figures and JSON files are written under `artifacts/scenarios/`.

## 6. Export a small static website demo (optional)

```bash
python -m src.website.export_dataset
```

This exports the first two metadata-sorted scenarios per waveform from `data/advanced` into `assets/data/demo/` and writes `manifest.json`. It is a small static demo export; it is not required for the live Simulator API.

## 7. Run the interactive website

```bash
python serve.py
```

Open <http://localhost:8000/>.

In **Simulator**:
1. Select `baseline` or `advanced`.
2. Select `CW`, `CHIRP`, or `COMPOSITE`.
3. Select Random to choose an existing scenario from the selected dataset, or Manual to enter an existing scenario ID.
4. Load the scenario. The website calculates both beamformers and displays the processing stages.
5. Open Visualization or Evaluation to inspect the same loaded scenario.

The local server exposes the scenario-list, scenario-result, and artifact endpoints used by the website.

## 8. Troubleshooting

- `ModuleNotFoundError: src`: run the command from the repository root.
- Missing scenario files: check that the selected dataset has been generated and that the scenario ID exists in the selected waveform.
- Website API or data loading error: start the site with `python serve.py` and open the local HTTP URL; do not open `index.html` directly using `file://`.
- Advanced generator refuses to run: its output directory already contains scenarios. Back up the data or configure a separate output directory rather than deleting data blindly.
- Missing plot or report: run the evaluator for the corresponding dataset and check the output folder.
