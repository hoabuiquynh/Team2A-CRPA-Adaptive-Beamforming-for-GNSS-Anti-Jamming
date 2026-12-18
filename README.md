# CRPA Adaptive Beamforming for GNSS Anti-Jamming

**DSP Final Project — Team 2A**

This project simulates a four-element Uniform Circular Array (UCA) receiving one jammer source and complex Gaussian background noise. It implements and compares two adaptive beamforming methods:

- **Baseline MVDR**
- **Advanced Robust MVDR** with adaptive diagonal loading

The project includes reproducible dataset generation, dataset validation, algorithm evaluation, scenario plots, and an interactive educational website. The simulation focuses on spatial interference suppression; it does not generate GNSS PRN codes or navigation messages.

## 1. Repository structure

```text
.
├── index.html                 # Educational website
├── serve.py                   # Local website and simulation API
├── requirements.txt           # Python dependencies
├── GROUP_INFO.md              # Team information
├── AI_USAGE.md                # AI usage declaration
├── configs/project.yaml       # Project configuration
├── docs/
│   ├── data-model.md           # Signal, geometry, and dataset specification
│   ├── interface.md            # Algorithm and website interface
│   └── usage.md                # Installation and run instructions
├── assets/
│   ├── css/style.css
│   ├── js/main.js
│   └── data/                   # Website summary and demo data
├── src/
│   ├── array/                  # Antenna geometry and steering vector
│   ├── data_generator/         # Signal and dataset generation
│   ├── algorithm/              # Baseline and advanced beamformers
│   ├── evaluator/              # Metrics, reports, and plots
│   ├── visualization/
│   └── website/                # Scenario JSON export
├── data/
│   ├── baseline/               # Shared reference scenarios
│   ├── advanced/               # Extended generated dataset
│   └── tests/                  # Small test dataset
├── reports/                    # Evaluation outputs
├── artifacts/                  # Per-scenario plots and JSON results
├── logs/                       # Meeting and work logs
└── slides/                     # Presentation files
```

## 2. System and datasets

| Item | Configuration |
|---|---|
| Array | 4-element UCA |
| RF carrier used for wavelength | 1575.42 MHz |
| Sampling frequency | 1 MHz |
| Samples per scenario | 1024 |
| Jammer sources | 1 |
| Jammer waveforms | CW, CHIRP, COMPOSITE |
| Reference/look direction | 0° |
| Background noise power | 1.0 |

The Baseline dataset contains 8 scenarios (2 CW, 3 CHIRP, 3 COMPOSITE), with JNR 20 dB and jammer AoA 60°. The Advanced dataset contains 1,000 scenarios across eight JNR levels from -5 dB to 30 dB. See [docs/data-model.md](docs/data-model.md) for the complete specification.

## 3. Installation

Use Python 3.10–3.12.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Run all commands from the repository root.

## 4. Main commands

Generate the Baseline dataset:

```bash
python -m src.data_generator.generate_baseline
```

Generate the Advanced dataset:

```bash
python -m src.data_generator.generate_upgraded
```

Validate datasets:

```bash
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/baseline'))"
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/advanced'))"
```

Evaluate the Advanced dataset:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced
```

Evaluate the Baseline dataset:

```bash
python -m src.evaluator.evaluate_dataset --dataset baseline
```

Run the interactive website:

```bash
python serve.py
```

Open <http://localhost:8000>. Select a dataset and waveform in **Simulator**, then choose a random scenario from that dataset or enter an existing scenario ID. The Visualization and Evaluation sections display results for the loaded scenario.

For additional commands and details, see [docs/usage.md](docs/usage.md).

## 5. Evaluation outputs

The evaluator writes the scenario-level CSV, aggregate JSON summary, summary plot, and console report to:

- `reports/algorithm_comparison/` for Advanced
- `reports/algorithm_comparison_baseline/` for Baseline

By default, it also creates eight plots and `evaluation.json` for the first scenario of each waveform under `artifacts/scenarios/`. Use `--artifacts N` to change the number of scenarios per waveform for which artifacts are generated.

## 6. Important data rules

- Beamforming algorithms receive inference data only.
- Ground truth and metadata are reserved for evaluation and validation.
- Do not use the true jammer AoA or ground-truth components to calculate beamforming weights.
- The 0° direction is the reference constraint of the beamformer; it is not a simulated GNSS satellite direction.
- Advanced scenarios include a simplified synthetic desired component for SINR evaluation. It is not a GNSS PRN or navigation-message simulation.
- Do not commit credentials, local virtual environments, or unrelated personal files.
