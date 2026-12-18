# Interface Specification

## 1. System interface

The project provides two interfaces:

1. Python interfaces for data generation, beamforming, and evaluation.
2. A browser-based educational interface served locally by `serve.py`.

**Interface version:** 1.0

## 2. Algorithm input

Both algorithms receive the received signal matrix and array parameters.

| Field | Type / shape | Unit | Required | Description |
|---|---|---|---|---|
| `X` | complex array (4, 1024) | Complex baseband | Yes | Received signals at the four antennas |
| `antenna_positions` | float array (4, 2) | m | Yes for advanced; optional for baseline | XY coordinates of antenna elements |
| `wavelength` | float scalar | m | Yes for advanced; optional for baseline | Array operating wavelength |

The algorithm must not receive `X_J`, `X_N`, `X_D`, `theta_J`, or scenario metadata when calculating its weights.

## 3. Python algorithm outputs

### Baseline MVDR

```python
output, weights = apply_beamformer(X, antenna_positions=positions, wavelength=wavelength)
```

| Output | Type / shape | Description |
|---|---|---|
| `output` | complex array (1024,) | Beamformed output \(w^H X\) |
| `weights` | complex array (4,) | Beamforming weights |

### Advanced Robust MVDR

```python
output, weights, loading = apply_beamformer(X, positions, wavelength)
```

| Output | Type / shape | Description |
|---|---|---|
| `output` | complex array (1024,) | Beamformed output \(w^H X\) |
| `weights` | complex array (4,) | Beamforming weights |
| `loading` | float scalar | Adaptive diagonal-loading value |

## 4. Evaluator interface

The evaluator receives inference data, ground truth, and the weights returned by an algorithm. Its metrics include `jammer_suppression_db`, `input_inr_db`, `output_inr_db`, `inr_improvement_db`, `null_depth_db`, `noise_output_power`, `output_sinr_db`, `sinr_improvement_db`, and `look_gain_db`.

The dataset evaluator writes:
- `scenario_results.csv`
- `summary.json`
- `summary.png`
- `console_output.txt`
- Per-scenario plots and `evaluation.json` under `artifacts/scenarios/`

## 5. Website input and operation

The Simulator accepts:
- `set`: `baseline` or `advanced`
- `waveform`: `CW`, `CHIRP`, or `COMPOSITE`
- `id`: an existing scenario ID in the selected dataset and waveform

Random mode selects an existing scenario ID from the selected dataset. It does not synthesize a new scenario at runtime.

## 6. Website API

The local server is started with:

```bash
python serve.py
```

The website uses these GET endpoints:

| Endpoint | Query parameters | Response |
|---|---|---|
| `/api/list` | `set`, `waveform` | Available scenario IDs |
| `/api/scenario` | `set`, `waveform`, `id` | Exported signal, array, metadata, algorithm outputs, weights, metrics, and beam patterns |
| `/api/artifacts` | `set`, `waveform`, `id` | Paths to generated scenario artifacts |

The scenario response contains the following top-level fields: `metadata`, `array`, `signal`, `jammer_angle_deg`, `algorithms`, and `covariance_abs`.

Each algorithm result contains `output`, `weights`, `diagonal_loading`, `metrics`, `reference_response`, and `beam_pattern`.

## 7. Versioning and compatibility

- Interface version: **1.0**
- Website version label: **1.0**
- The inference keys and algorithm function signatures in this document define the current interface.
- Changes to required input keys, output tuple structure, metric keys, or website API fields must be reflected in this document and coordinated with the website and evaluator.
