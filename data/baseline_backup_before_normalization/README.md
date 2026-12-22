# Baseline dataset

This folder contains the shared reference dataset used for the project.

- 8 scenarios: 2 CW, 3 CHIRP, and 3 COMPOSITE.
- Target JNR: 20 dB.
- Jammer AoA: 60°.
- Sampling rate: 1 MHz; 1,024 samples per antenna.
- Four-element UCA; background noise power: 1.0.
- The desired component is zero in this dataset.

Each waveform folder stores matching `inference/`, `ground_truth/`, and `metadata/` files. See [../../docs/data-model.md](../../docs/data-model.md) for field definitions.

Regenerate with:

```bash
python -m src.data_generator.generate_baseline
```