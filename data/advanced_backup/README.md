# Advanced dataset

This folder contains the team's extended dataset for algorithm evaluation.

- 1,000 scenarios: 334 CW, 333 CHIRP, and 333 COMPOSITE.
- JNR levels: -5, 0, 5, 10, 15, 20, 25, and 30 dB (125 scenarios per level).
- Random jammer AoA from 0° to 359°.
- CHIRP bandwidth from 50 kHz to 200 kHz.
- Background noise power: 1.0.
- A simplified desired component is included for SINR evaluation; it is not a GNSS satellite waveform.

Each waveform folder contains matching `inference/`, `ground_truth/`, and `metadata/` files. See [../../docs/data-model.md](../../docs/data-model.md).

Generate with:

```bash
python -m src.data_generator.generate_upgraded
```

The generator refuses to write into a folder that already contains scenarios.