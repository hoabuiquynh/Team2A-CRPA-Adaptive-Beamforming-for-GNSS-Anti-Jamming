# Data Model — CRPA Adaptive Beamforming

## 1. Scope

The project models a four-element Uniform Circular Array (UCA) receiving one spatial jammer, independent complex Gaussian background noise, and (in the Advanced dataset) a simplified synthetic desired component used for SINR evaluation.

The project evaluates spatial interference suppression. It does **not** synthesize GNSS PRN codes, satellite navigation messages, or a complete GNSS receiver. The 0° beamformer reference direction is a look-direction constraint, not a simulated satellite direction.

## 2. Dataset inventory

| Dataset | CW | CHIRP | COMPOSITE | Total |
|---|---:|---:|---:|---:|
| Baseline | 2 | 3 | 3 | 8 |
| Advanced | 334 | 333 | 333 | 1,000 |
| Tests | 4 | 4 | 4 | 12 |

Each waveform folder contains `inference/`, `ground_truth/`, and `metadata/`. A scenario ID links the three corresponding files.

```text
data/<dataset>/<WAVEFORM>/
├── inference/scenario_XXXX.npz
├── ground_truth/scenario_XXXX.npz
└── metadata/scenario_XXXX.json
```

## 3. Array and sampling configuration

| Parameter | Value |
|---|---:|
| Number of antennas | 4 |
| Geometry | Uniform Circular Array (UCA) |
| RF carrier used for wavelength | 1575.42 MHz |
| Speed of light | 3 × 10⁸ m/s |
| Wavelength | c / 1575.42 MHz ≈ 0.1904254 m |
| Adjacent antenna spacing | λ / 2 |
| UCA radius | λ / (2√2) |
| Sampling frequency | 1 MHz |
| Samples per scenario | 1024 |
| Number of jammer sources | 1 |
| Reference/look direction | 0° |

The RF carrier is used to determine the array wavelength and geometry. The simulated jammer waveforms are complex baseband signals.

### 3.1 Antenna positions

The four elements lie in the XY plane.

| Antenna | Angular position |
|---|---:|
| Antenna 1 | 90° |
| Antenna 2 | 0° |
| Antenna 3 | 270° |
| Antenna 4 | 180° |

Angle convention:
- 0° points along the positive X-axis.
- Positive angles increase counter-clockwise.
- Angles are expressed in degrees.

### 3.2 Steering vector

The implementation uses:

\[
a_m(\theta)=\exp\left[-j\frac{2\pi}{\lambda}
(x_m\cos\theta+y_m\sin\theta)\right]
\]

where \(x_m,y_m\) are the coordinates of antenna \(m\), \(\lambda\) is the wavelength, and \(\theta\) is the direction of arrival.

## 4. Inference data

Beamforming algorithms receive inference data only.

File format: `.npz`

| Key | Shape | Type | Meaning |
|---|---|---|---|
| `X` | (4, 1024) | complex64 | Received signal at the four antennas |
| `fs` | scalar | float32 | Sampling frequency in Hz |
| `antenna_positions` | (4, 2) | float32 | Antenna coordinates in meters |
| `wavelength` | scalar | float32 | Operating wavelength in meters |

The received data is formed as:

\[
X=X_J+X_N+X_D
\]

where \(X_J\) is the jammer contribution, \(X_N\) is background noise, and \(X_D\) is the optional desired component. In Baseline scenarios, \(X_D\) is zero. Advanced scenarios contain a generated desired component.

## 5. Ground-truth data

Ground truth is reserved for validation and evaluation; beamforming algorithms must not use it to calculate weights.

File format: `.npz`

| Key | Shape | Type | Meaning |
|---|---|---|---|
| `X_J` | (4, 1024) | complex64 | Jammer contribution at each antenna |
| `X_N` | (4, 1024) | complex64 | Background noise at each antenna |
| `X_D` | (4, 1024) | complex64 | Desired component; zero in Baseline |
| `s_J` | (1024,) | complex64 | Transmitted jammer baseband waveform |
| `theta_J` | scalar | float32 | True jammer AoA in degrees |

`X_D` is a simplified synthetic reference component for SINR analysis. It is not a GNSS PRN or navigation-message signal.

## 6. Scenario metadata

Each scenario has a JSON metadata file. Common fields include:

| Field | Meaning |
|---|---|
| `scenario_id` | Scenario identifier |
| `waveform` | CW, Chirp, or Composite |
| `theta_deg` | Jammer AoA in degrees |
| `jnr_db` | Target jammer-to-noise ratio |
| `jammer_power` | Target jammer power |
| `noise_power` | Background noise power |
| `seed` | Random seed |
| `desired_snr_db` | Desired-component SNR setting; null for Baseline |
| `desired_doa_offset_deg` | Desired-component angular offset |

Waveform-specific fields:
- CW: `jammer_frequency`, `initial_phase`.
- CHIRP: `center_frequency`, `bandwidth`, `sweep_rate`, `initial_phase`.
- COMPOSITE: `cw_frequency`, `chirp_center_frequency`, `chirp_bandwidth`, `sweep_rate`, and the initial phases of both components.

Metadata supports inspection and validation. Do not use the true jammer AoA, target JNR, or other scenario metadata to make scenario-specific beamforming decisions.

## 7. Signal models

### 7.1 CW jammer

\[
s_J[n]=A\exp\left(j\left(2\pi f_c\frac{n}{f_s}+\phi\right)\right)
\]

The reference jammer frequency is 100 kHz.

### 7.2 CHIRP jammer

The complex baseband chirp is generated using a linearly swept instantaneous frequency:

\[
s_J(t)=A\exp\left(j2\pi\left(f_0t+\frac{1}{2}kt^2\right)+j\phi\right)
\]

The center frequency is 100 kHz. Advanced scenarios vary the bandwidth from 50 kHz to 200 kHz.

### 7.3 COMPOSITE jammer

The composite waveform is the sum of one CW component and one chirp component:

\[
s_J[n]=s_{CW}[n]+s_{CHIRP}[n]
\]

The sum is scaled to the target jammer power. Both components share the same spatial direction, so they represent one jammer source.

### 7.4 Background noise

Independent complex Gaussian noise is generated for each antenna:

\[
n_m[n]=\sqrt{\frac{P_N}{2}}(u+jv)
\]

where \(u\) and \(v\) are independent standard Gaussian random variables. The configured noise power is 1.0.

### 7.5 Desired component in Advanced data

The Advanced generator adds a simplified complex Gaussian desired component. Its SNR is selected from -10, 0, and 10 dB, and its direction is offset randomly within ±3° of the 0° reference direction. Per-antenna gain and phase errors are also applied. This component allows the evaluator to calculate SINR-related metrics; it is not a simulated GNSS satellite waveform.

## 8. Baseline and Advanced configurations

### Baseline

- 8 scenarios: 2 CW, 3 CHIRP, and 3 COMPOSITE.
- Target JNR: 20 dB.
- Jammer AoA: 60°.
- CW reference frequency: 100 kHz.
- CHIRP reference center frequency: 100 kHz and bandwidth: 100 kHz.
- Background noise power: 1.0.
- Desired component: zero.

### Advanced

- 1,000 scenarios: 334 CW, 333 CHIRP, and 333 COMPOSITE.
- JNR levels: -5, 0, 5, 10, 15, 20, 25, and 30 dB; 125 scenarios per level.
- Jammer AoA: randomized over integer degrees from 0° to 359°.
- CHIRP bandwidth: randomized from 50 kHz to 200 kHz.
- Background noise power: 1.0.
- Desired-component SNR: selected from -10, 0, and 10 dB.
- Desired-component direction offset: randomized within ±3° of the reference direction.

## 9. Algorithm/evaluator data boundary

| Data | Beamformer | Evaluator |
|---|---|---|
| Inference `X` | Allowed | Allowed |
| Antenna positions | Allowed | Allowed |
| Wavelength | Allowed | Allowed |
| Sampling rate | Not needed by current weight calculation | Available |
| `X_J`, `X_N`, `X_D` | Not allowed | Allowed |
| `theta_J` | Not allowed | Allowed |
| Scenario metadata | Not allowed for weight decisions | Allowed |

The beamformer calculates its output as \(y=w^H X\). The current performance evaluator normalizes weights as \(w_{eval}=w/\|w\|_2\) when calculating input/output powers and SINR-related quantities. Beam-pattern and reference-response calculations use the returned weights as implemented in `performance.py`.

## 10. Evaluation metrics

The evaluator reports:
- Jammer suppression (dB).
- Input and output INR (dB), and INR improvement (dB).
- Null depth (dB).
- Input/output jammer and noise powers.
- Output SINR and SINR improvement when a nonzero desired component is available.
- Look-direction gain and weight norm.

The dataset evaluation script labels a result `PASS` when output INR is less than or equal to 0 dB; otherwise it labels it `FAIL`. This is the project's evaluation rule, not a universal performance guarantee.

## 11. Validation

Run:

```bash
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/baseline'))"
python -c "from src.data_generator.dataset_validator import validate_dataset; print(validate_dataset('data/advanced'))"
```

The validator checks signal decomposition and measured jammer-to-noise ratio against the target JNR in metadata.
