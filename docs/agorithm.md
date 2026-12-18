# Adaptive Beamforming Algorithms — Specification and Usage

## 1. Purpose and scope

This project implements and compares two adaptive beamformers for suppressing one spatial jammer received by a four-element Uniform Circular Array (UCA):

1. **Baseline MVDR** — conventional Minimum Variance Distortionless Response beamforming with fixed diagonal loading.
2. **Advanced Robust MVDR** — MVDR with adaptive diagonal loading based on the estimated covariance matrix condition number.

Both methods preserve the response in the 0° reference direction while minimizing output power. The simulated task is spatial jammer suppression in complex baseband data. The project does not implement GNSS acquisition/tracking, PRN processing, navigation decoding, or multi-jammer null steering.

## 2. Common signal and array model

For \(M\) antenna channels and \(K\) time samples, the received matrix is:

\[
X \in \mathbb{C}^{M\times K}.
\]

The data generator constructs:

\[
X=X_J+X_N+X_D,
\]

where \(X_J\) is the jammer contribution, \(X_N\) is independent complex Gaussian background noise, and \(X_D\) is an optional simplified desired component. The Baseline dataset has \(X_D=0\).

The array is a four-element UCA. Its steering vector is:

\[
a(\theta)_m =
\exp\left[-j\frac{2\pi}{\lambda}
(x_m\cos\theta+y_m\sin\theta)\right].
\]

The angle convention is 0° along +X and increases counter-clockwise. Both beamformers use the steering vector at **0°** as their distortionless reference constraint.

The beamformed output is:

\[
y=w^H X,
\]

where \(w\) is the complex weight vector and \(H\) denotes conjugate transpose.

## 3. Sample covariance matrix

Both algorithms use the same sample covariance estimator in `src/algorithm/common/covariance.py`:

\[
\widehat{R}_{xx}=\frac{1}{K}XX^H.
\]

The matrix is \(M\times M\). The implementation uses all antenna channels and all samples in the supplied inference matrix.

No ground-truth component or metadata is used to estimate the covariance matrix.

## 4. Baseline MVDR

### 4.1 Objective

The MVDR weight vector minimizes output power while maintaining unit response in the reference direction:

\[
\min_w w^H R_{xx}w
\quad \text{subject to} \quad
w^H a(0^\circ)=1.
\]

### 4.2 Fixed diagonal loading

Before solving the MVDR system, the implementation adds a fixed diagonal-loading term:

\[
R_L=R_{xx}+
\alpha\frac{\operatorname{tr}(R_{xx})}{M}I,
\]

where the default `diagonal_loading` parameter is \(\alpha=0.01\).

The loading is scaled by the average covariance diagonal power. This regularizes the covariance matrix and improves numerical stability.

### 4.3 Weight calculation

The implementation solves the linear system:

\[
R_Lq=a(0^\circ)
\]

and calculates:

\[
w=\frac{q}{a(0^\circ)^Hq}.
\]

The code uses `numpy.linalg.solve`; it does not explicitly form the inverse covariance matrix.

### 4.4 Python interface

```python
from src.algorithm.baseline.beamformer import apply_beamformer

output, weights = apply_beamformer(
    X,
    diagonal_loading=0.01,
    antenna_positions=positions,
    wavelength=wavelength,
)
```

Inputs:
- `X`: complex received matrix with shape `(M, K)`.
- `diagonal_loading`: fixed loading coefficient; default 0.01.
- `antenna_positions`: antenna coordinates; optional when the default array geometry is used.
- `wavelength`: array wavelength; optional when the default wavelength is used.

Returns:
- `output`: complex beamformed sequence with shape `(K,)`.
- `weights`: complex beamforming vector with shape `(M,)`.

## 5. Advanced Robust MVDR

### 5.1 Motivation

The performance of MVDR depends on the quality and conditioning of the estimated covariance matrix. Finite sample support, strong interference, or correlated channels can make the matrix poorly conditioned. Advanced Robust MVDR replaces the fixed loading coefficient with an adaptive loading value calculated from the covariance eigenvalues.

### 5.2 Adaptive diagonal loading

`adaptive_diagonal_loading()` calculates the eigenvalues of the covariance matrix:

\[
\lambda_{\min}=\min_i\lambda_i,\qquad
\lambda_{\max}=\max_i\lambda_i.
\]

The target maximum condition number is 1000 by default. The loading value is:

\[
\delta =
\max\left(
0,\frac{\lambda_{\max}-1000\lambda_{\min}}{1000-1}
\right).
\]

The loaded covariance matrix is:

\[
R_L=R_{xx}+\delta I.
\]

If the estimated covariance matrix already satisfies the target condition-number bound, the calculated loading is zero.

### 5.3 Weight calculation

Advanced Robust MVDR uses the same distortionless MVDR solution with the adaptively loaded covariance matrix:

\[
R_Lq=a(0^\circ),
\qquad
w=\frac{q}{a(0^\circ)^Hq}.
\]

The system is solved with `numpy.linalg.solve`.

### 5.4 Python interface

```python
from src.algorithm.advanced.beamformer import apply_beamformer

output, weights, loading = apply_beamformer(
    X,
    antenna_positions=positions,
    wavelength=wavelength,
)
```

Inputs:
- `X`: complex received matrix with shape `(M, K)`.
- `antenna_positions`: antenna coordinates.
- `wavelength`: array wavelength.

Returns:
- `output`: complex beamformed sequence with shape `(K,)`.
- `weights`: complex beamforming vector with shape `(M,)`.
- `loading`: adaptive diagonal-loading value \(\delta\).

## 6. Comparison

| Feature | Baseline MVDR | Advanced Robust MVDR |
|---|---|---|
| Covariance estimator | Sample covariance | Sample covariance |
| Steering constraint | 0° | 0° |
| Diagonal loading | Fixed coefficient, default 0.01 | Adaptive, target condition number 1000 |
| Linear solver | `numpy.linalg.solve` | `numpy.linalg.solve` |
| Output | Signal and weights | Signal, weights, loading |
| Primary purpose | Reference adaptive beamformer | Improve robustness to covariance conditioning |

The Advanced method changes the covariance regularization, not the reference direction or the underlying MVDR constraint.

## 7. Data interface and algorithm data boundary

The algorithms consume inference data and array parameters. The standard project inference file contains:

| Field | Shape | Type | Use |
|---|---|---|---|
| `X` | `(4, 1024)` | `complex64` | Required received signal matrix |
| `antenna_positions` | `(4, 2)` | `float32` | Array geometry |
| `wavelength` | scalar | `float32` | Steering-vector calculation |
| `fs` | scalar | `float32` | Stored sampling rate; not used in current weight calculation |

The beamforming functions do not accept or require:
- `X_J`, `X_N`, or `X_D`.
- True jammer AoA `theta_J`.
- JNR, waveform labels, or other scenario metadata.

These fields belong to the evaluator and validator. This separation prevents the algorithm from using the known answer to place a null at the true jammer direction.

### 7.1 Using the project datasets

```python
import numpy as np
from src.algorithm.baseline.beamformer import apply_beamformer

file = "data/advanced/CW/inference/scenario_0000.npz"

with np.load(file, allow_pickle=False) as data:
    X = data["X"]
    positions = data["antenna_positions"]
    wavelength = float(data["wavelength"])

output, weights = apply_beamformer(
    X,
    antenna_positions=positions,
    wavelength=wavelength,
)
```

For Advanced Robust MVDR, import `apply_beamformer` from `src.algorithm.advanced.beamformer`; it returns three values instead of two.

## 8. Evaluation metrics

The evaluator uses ground-truth components only after the beamformer has produced its output and weights. The reported metrics include:

- **Jammer suppression (dB):** reduction in jammer power from input to beamformed output.
- **Input INR (dB):** input jammer power relative to input noise power.
- **Output INR (dB):** output jammer power relative to output noise power.
- **INR improvement (dB):** input INR minus output INR.
- **Null depth (dB):** attenuation of the beam response in the true jammer direction relative to the peak response.
- **Noise output power:** noise power at the beamformer output.
- **Output SINR and SINR improvement:** calculated when a nonzero desired component is available.
- **Look gain:** response in the 0° reference direction, normalized as implemented by the evaluator.

The current evaluator's PASS/FAIL label is based on output INR: `PASS` when `output_inr_db <= 0`, otherwise `FAIL`. This is the project's reporting criterion.

## 9. Running evaluation

Evaluate the Advanced dataset:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced
```

Evaluate the Baseline dataset:

```bash
python -m src.evaluator.evaluate_dataset --dataset baseline
```

Generate detailed plots for more than the default one scenario per waveform:

```bash
python -m src.evaluator.evaluate_dataset --dataset advanced --artifacts 2
```

The evaluator writes a scenario-results CSV, aggregate JSON summary, summary figure, and console report under `reports/`. Detailed per-scenario figures and `evaluation.json` are saved under `artifacts/scenarios/`.

## 10. Computational characteristics

For \(M\) antenna channels and \(K\) samples:
- Covariance estimation costs \(O(M^2K)\).
- The eigenvalue calculation used for Advanced diagonal loading is approximately \(O(M^3)\).
- The linear system solve is approximately \(O(M^3)\).

For the project's four-element array, the matrix operations are small. The cost grows with the number of antenna channels.

## 11. Current scope and limitations

The delivered implementation is designed and tested around the project's four-channel UCA data format and a single jammer source. Although the steering-vector function accepts supplied antenna positions and wavelength, this alone does not make the complete project a general arbitrary-array or arbitrary-dataset solution.

Current algorithm characteristics and limitations:
- The look direction is fixed at 0°; there is no user-configurable look-direction argument in the beamformer interfaces.
- The algorithm does not estimate jammer AoA. It adapts weights from the received covariance matrix and the fixed reference steering vector.
- It is designed for one jammer source in the supplied task; explicit multi-jammer AoA estimation and null assignment are not implemented.
- It expects a two-dimensional complex array with antenna channels on axis 0 and time samples on axis 1.
- Advanced Robust MVDR adapts diagonal loading using the covariance eigenvalues; it does not estimate steering-vector uncertainty or perform a separate robust DOA search.
- A different antenna geometry, channel count, waveform/data schema, or reference direction must be supplied consistently and may require adapting the surrounding generator, evaluator, and interface.

For a challenge dataset from another team, first confirm its channel ordering, array geometry, wavelength, signal matrix orientation, sampling format, and reference-direction convention. Do not assume that matching the file extension alone guarantees compatibility.

## 12. Main source files

| File | Responsibility |
|---|---|
| `src/algorithm/common/covariance.py` | Sample covariance estimation |
| `src/algorithm/baseline/mvdr.py` | Fixed-loaded MVDR weight calculation |
| `src/algorithm/baseline/beamformer.py` | Baseline output and weights |
| `src/algorithm/advanced/diagonal_loading.py` | Adaptive diagonal loading |
| `src/algorithm/advanced/robust_mvdr.py` | Robust MVDR weight calculation |
| `src/algorithm/advanced/beamformer.py` | Advanced output, weights, and loading |
| `src/array/antenna_array.py` | Default UCA geometry and steering vector |