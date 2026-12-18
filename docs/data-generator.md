# Data Generator — Specification and Usage

## 1. Purpose

The data generator creates reproducible multi-antenna complex-baseband scenarios for evaluating adaptive beamforming. Each scenario represents a four-element Uniform Circular Array (UCA) receiving:

- One spatial jammer.
- Independent complex Gaussian background noise at each antenna.
- An optional simplified desired component used by the Advanced dataset for SINR evaluation.

The generator supports three jammer waveform families: **CW**, **CHIRP**, and **COMPOSITE**. COMPOSITE combines a CW and a CHIRP waveform but models them as one jammer source with a common direction of arrival (AoA).

The dataset is synthetic. It does not generate GNSS PRN codes, navigation messages, or a complete GNSS receiver signal.

## 2. System configuration

The scenario builder uses the following fixed system dimensions and sampling configuration:

| Parameter | Value |
|---|---:|
| Antennas | 4 |
| Array geometry | UCA |
| RF carrier used for array wavelength | 1575.42 MHz |
| Wavelength | \(c/f_c\), approximately 0.190425 m |
| UCA radius | \(\lambda/(2\sqrt{2})\) |
| Sampling frequency | 1 MHz |
| Samples per scenario | 1024 |
| Jammer sources | 1 |
| CW frequency | 100 kHz |
| CHIRP center frequency | 100 kHz |
| Default background noise power | 1.0 |

Antenna positions are ordered at angular coordinates `[90°, 0°, 270°, 180°]`. The angle convention is 0° on the positive X-axis, with angles increasing counter-clockwise.

The array steering vector used to place the jammer is:

\[
a(\theta)_m =
\exp\left[-j\frac{2\pi}{\lambda}
(x_m\cos\theta+y_m\sin\theta)\right].
\]

The jammer contribution at the array is \(X_J=a(\theta_J)s_J\).

## 3. Waveform generation

### 3.1 CW

`cw_generator.py` generates a complex sinusoid:

\[
s_{CW}[n] = A\exp\left(j(2\pi f n/f_s+\phi)\right).
\]

The default frequency is 100 kHz. Amplitude is selected from the requested jammer power and phase is randomly generated from the scenario seed.

### 3.2 CHIRP

`chirp_generator.py` generates a linear frequency-swept complex signal:

\[
s_{CHIRP}(t)=A\exp\left(j2\pi(f_0t+\tfrac{1}{2}kt^2)+j\phi\right),
\]

where \(f_0=f_c-B/2\), \(f_c=100\) kHz, and \(k=B/T\). The Advanced generator samples bandwidth uniformly between 50 kHz and 200 kHz.

### 3.3 COMPOSITE

`composite_data_generator.py` adds one CW and one CHIRP component:

\[
s_J[n]=s_{CW}[n]+s_{CHIRP}[n].
\]

The sum is scaled so its measured average power matches the requested jammer power. Both components use the same jammer AoA; this is one composite jammer source, not two independently located jammers.

### 3.4 Background noise

`noise_generator.py` creates independent complex Gaussian noise for every antenna:

\[
n_m[n]=\sqrt{\frac{P_N}{2}}(u_m[n]+jv_m[n]),
\]

where \(u_m[n]\) and \(v_m[n]\) are independent standard normal random variables. The default noise power is 1.0.

### 3.5 Desired component in Advanced scenarios

`desired_signal.py` creates an optional complex Gaussian desired signal and spatially maps it using the array steering vector. The Advanced parameter sampler selects desired SNR from `[-10, 0, 10]` dB and an AoA offset uniformly from -3° to +3° relative to the 0° reference direction. Per-antenna gain and phase perturbations are included.

This is a simplified reference signal for SINR measurement, not a GNSS satellite waveform. Baseline scenarios set the desired component to zero.

## 4. JNR and scenario parameter sampling

The Advanced parameter sampler defines:

| Parameter | Sampling rule |
|---|---|
| JNR | `[-5, 0, 5, 10, 15, 20, 25, 30]` dB |
| Jammer AoA | Integer degree from 0° to 359° |
| Noise power | 1.0 |
| CHIRP / COMPOSITE bandwidth | Uniform from 50 kHz to 200 kHz |
| Desired SNR | Choice of -10, 0, or 10 dB |
| Desired AoA offset | Uniform from -3° to +3° |

`create_jnr_schedule()` distributes the available JNR levels as evenly as possible over the requested number of scenarios, then shuffles the schedule. For the final Advanced configuration of 1,000 scenarios, each of the eight JNR levels occurs 125 times.

The waveform types are also shuffled before generation. Scenario-specific random seeds are derived from the base seed and scenario ID, so the generated scenarios are reproducible for the same inputs and generation order.

## 5. Dataset configurations

### 5.1 Baseline dataset

The final Baseline generation command creates eight reference scenarios:

| Waveform | Number of scenarios |
|---|---:|
| CW | 2 |
| CHIRP | 3 |
| COMPOSITE | 3 |
| **Total** | **8** |

Configuration:
- Base seed: `42`.
- JNR: 20 dB.
- Jammer AoA: 60°.
- Noise power: 1.0.
- CHIRP / COMPOSITE bandwidth: default 100 kHz.
- Desired component: disabled (`None`).

Command:

```bash
python -m src.data_generator.generate_baseline
```

The Baseline generator uses the general dataset-generation function and obtains the next available scenario ID under the output directory. Therefore, running it again can append scenarios rather than recreate a clean eight-scenario dataset.

### 5.2 Advanced dataset

The final Advanced generation command creates 1,000 scenarios:

| Waveform | Number of scenarios |
|---|---:|
| CW | 334 |
| CHIRP | 333 |
| COMPOSITE | 333 |
| **Total** | **1,000** |

Configuration:
- Base seed: `2026`.
- JNR levels: -5 to 30 dB in 5 dB steps, 125 scenarios per level.
- Random jammer AoA.
- Variable CHIRP / COMPOSITE bandwidth.
- Noise power: 1.0.
- Desired SNR and desired AoA offset are sampled as described above.

Command:

```bash
python -m src.data_generator.generate_upgraded
```

The Advanced generator refuses to write if the output directory already contains scenario files. This prevents accidental mixing of a new generation with existing data.

### 5.3 Test dataset

`generate_dataset()` can also create a smaller dataset. The test dataset used in this project contains 12 scenarios: 4 CW, 4 CHIRP, and 4 COMPOSITE.

The general function accepts scenario counts, a base seed, and an output directory:

```python
from src.data_generator.dataset_generator import generate_dataset

generate_dataset(
    num_cw=4,
    num_chirp=4,
    num_composite=4,
    seed=2026,
    output_root="data/tests",
)
```

## 6. Output directory and file format

Each scenario is saved as three files sharing the same scenario ID:

```text
data/<dataset>/<WAVEFORM>/
├── inference/
│   └── scenario_XXXX.npz
├── ground_truth/
│   └── scenario_XXXX.npz
└── metadata/
    └── scenario_XXXX.json
```

Waveform directory names are normalized to uppercase: `CW`, `CHIRP`, and `COMPOSITE`.

### 6.1 Inference NPZ

| Key | Shape | Type | Description |
|---|---|---|---|
| `X` | `(4, 1024)` | `complex64` | Received signal, including jammer, noise, and optional desired component |
| `fs` | scalar | `float32` | Sampling frequency in Hz |
| `antenna_positions` | `(4, 2)` | `float32` | Antenna XY coordinates in meters |
| `wavelength` | scalar | `float32` | Array wavelength in meters |

The received matrix is formed as:

\[
X=X_J+X_N+X_D.
\]

For Baseline scenarios, \(X_D=0\).

### 6.2 Ground-truth NPZ

| Key | Shape | Type | Description |
|---|---|---|---|
| `X_J` | `(4, 1024)` | `complex64` | Jammer contribution at each antenna |
| `X_N` | `(4, 1024)` | `complex64` | Background noise at each antenna |
| `X_D` | `(4, 1024)` | `complex64` | Desired component; zero in Baseline |
| `s_J` | `(1024,)` | `complex64` | Transmitted jammer waveform |
| `theta_J` | scalar | `float32` | True jammer AoA in degrees |

### 6.3 Metadata JSON

Metadata includes the scenario ID, waveform name, jammer AoA, target JNR, jammer and noise powers, seed, and waveform-specific parameters. Advanced metadata also records the desired SNR and desired AoA offset.

Metadata and ground truth are for validation and evaluation. They must not be supplied to the beamforming algorithm to make scenario-specific decisions.

## 7. Validation

`dataset_validator.py` provides:

```python
from src.data_generator.dataset_validator import validate_dataset, validate_scenario

count = validate_dataset("data/advanced")
measured_jnr, target_jnr = validate_scenario(
    "data/advanced", "CW", 0
)
```

Command-line validation:

```bash
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/baseline'))"
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/advanced'))"
```

The validator:
1. Iterates through the `CW`, `CHIRP`, and `COMPOSITE` metadata directories.
2. Loads the corresponding inference and ground-truth NPZ files.
3. Checks exact reconstruction of `X` from `X_J + X_N + X_D` (or `X_J + X_N` when `X_D` is absent).
4. Measures JNR from the jammer waveform and received noise.
5. Compares measured JNR with metadata using a tolerance of 0.25 dB.

`validate_dataset()` returns the number of scenarios validated. The current validator uses assertions for failed consistency and JNR checks.

## 8. Reproducibility and extension

To reproduce a dataset, use the same base seed, scenario counts, parameter-sampling logic, and output path. The scenario seed is derived from the base seed and scenario ID.

The current generator is designed for one jammer source and a four-antenna array. It varies jammer waveform, AoA, JNR, and selected signal parameters, but it does not currently generate multiple independent jammer directions, arbitrary antenna counts, measured RF recordings, or arbitrary user-defined waveform plug-ins. Such extensions require corresponding updates to the scenario builder, saved data schema, validator, and algorithm/evaluator interfaces.

## 9. Main source files

| File | Responsibility |
|---|---|
| `parameter_sampler.py` | JNR schedule and randomized Advanced parameters |
| `cw_generator.py` | CW waveform |
| `chirp_generator.py` | CHIRP waveform |
| `noise_generator.py` | Independent complex Gaussian noise |
| `desired_signal.py` | Optional desired reference component |
| `scenario_builder.py` | Spatially maps components and assembles scenario arrays |
| `cw_data_generator.py` | CW scenario and metadata |
| `chirp_data_generator.py` | CHIRP scenario and metadata |
| `composite_data_generator.py` | Composite scenario and metadata |
| `dataset_saver.py` | Saves NPZ and JSON files |
| `dataset_generator.py` | Scenario IDs, seeds, dataset generation |
| `generate_baseline.py` | Baseline generation entry point |
| `generate_upgraded.py` | Advanced generation entry point |
| `dataset_validator.py` | Dataset consistency and JNR validation |