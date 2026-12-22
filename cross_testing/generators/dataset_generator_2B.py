"""
CRPA Adaptive Beamforming for GNSS Anti-Jamming - team 2B dataset generator (Baseline v1.0).
Standalone file, only needs numpy. Same data as the generators in the 2B_DSP_CRPA repository.

Array: UCA, M = 4 antennas in the XY plane. Antenna 1 at 90 deg, 2 at 0 deg, 3 at 270 deg, 4 at 180 deg.
Spacing d = lambda/2, radius R = d/sqrt(2), f_RF = 1575.42 MHz, fs = 1 MHz, K = 1024 samples.
Steering vector: a_m(theta) = exp[-j (2 pi / lambda) (x_m cos(theta) + y_m sin(theta))].
Signal model: X = X_J + X_N, one jammer per scenario, complex AWGN (power 1 per antenna).

Two datasets:
    baseline   jammer types cycled cw -> chirp -> composite; theta in [0, 360) deg, JNR in [0, 60] dB,
               chirp centred at 100 kHz, bandwidth 50-600 kHz, sweep period 0.128-1.024 ms
    challenge  same interface, one effect per scenario (field `effect`):
               moving    jammer angle drifts 10-40 deg during the record (theta_J = mean angle)
               mismatch  RF chain errors, std 1 dB / 10 deg (on jammer and noise)
               adc8      JNR 70-90 dB through an 8-bit ADC with AGC (quantisation error inside X_N)
               near_ref  jammer within +-5 deg of the reference direction 0 deg
               strong    JNR 70-90 dB, ideal receiver
               none      plain scenario (control)

Files (one scenario = two .npz with the same name):
    <out>/inference/<name>.npz      X (4, 1024) complex64, fs, antenna_positions (4, 2), wavelength, scenario_id
    <out>/ground_truth/<name>.npz   X_J, X_N (4, 1024) complex64, s_J (1024,) complex64, theta_J + metadata:
                                    scenario_id, seed, effect, jammer_type, jnr_db, jammer_power, noise_power,
                                    phase0, f_cw, f_start, f_end, sweep_period, cw_ratio
                                    (challenge also: theta_start, theta_end, gain_err_db, phase_err_deg, adc_bits)
    <out>/manifest.json

Usage:
    python dataset_generator_2B.py --out 2B_baseline                          # 1000 scenarios, seed 222
    python dataset_generator_2B.py --out 2B_challenge --challenge             # 1000 scenarios, seed 223
    python dataset_generator_2B.py --check 2B_baseline

The same seed and options always reproduce the same data.
"""
import argparse
import glob
import json
import os

import numpy as np

C = 299_792_458.0
F_RF = 1575.42e6
FS = 1.0e6
K = 1024
M = 4
F_J = 100e3
WAVELENGTH = C / F_RF
NOISE_POWER = 1.0
JAMMER_TYPES = ("cw", "chirp", "composite")
EFFECTS = ("moving", "mismatch", "adc8", "near_ref", "strong", "none")


# ---------------------------------------------------------------- array
def antenna_positions():
    R = (WAVELENGTH / 2) / np.sqrt(2)
    ang = np.deg2rad([90, 0, 270, 180])
    return np.stack([R * np.cos(ang), R * np.sin(ang)], axis=1)


def steering_vector(theta_deg, pos=None, lam=WAVELENGTH):
    """Scalar angle -> (4,), array of N angles -> (4, N)."""
    pos = antenna_positions() if pos is None else pos
    th = np.deg2rad(np.atleast_1d(np.asarray(theta_deg, float)))
    a = np.exp(-1j * 2 * np.pi / lam * (np.outer(pos[:, 0], np.cos(th)) + np.outer(pos[:, 1], np.sin(th))))
    return a[:, 0] if np.ndim(theta_deg) == 0 else a


# ---------------------------------------------------------------- jammer and noise
def cw(power, phase0, f=F_J):
    t = np.arange(K) / FS
    return np.sqrt(power) * np.exp(1j * (2 * np.pi * f * t + phase0))


def chirp(power, phase0, f_start, f_end, period):
    t = np.arange(K) / FS
    tau = np.mod(t, period)
    rate = (f_end - f_start) / period
    return np.sqrt(power) * np.exp(1j * (2 * np.pi * (f_start * tau + 0.5 * rate * tau ** 2) + phase0))


def random_jammer(jtype, jnr_db, rng):
    P = NOISE_POWER * 10 ** (jnr_db / 10)
    phase0 = float(rng.uniform(0, 2 * np.pi))
    info = dict(jammer_type=jtype, jnr_db=jnr_db, jammer_power=P, noise_power=NOISE_POWER, phase0=phase0,
                f_cw=np.nan, f_start=np.nan, f_end=np.nan, sweep_period=np.nan, cw_ratio=np.nan)
    if jtype == "cw":
        info["f_cw"] = F_J
        return cw(P, phase0), info
    B = float(rng.uniform(50e3, 600e3))
    f0, f1 = F_J - B / 2, F_J + B / 2
    if rng.random() < 0.5:
        f0, f1 = f1, f0
    T = float(rng.uniform(0.128e-3, K / FS))
    info.update(f_start=f0, f_end=f1, sweep_period=T)
    if jtype == "chirp":
        return chirp(P, phase0, f0, f1, T), info
    r = float(rng.uniform(0.2, 0.8))
    s = cw(r * P, phase0) + chirp((1 - r) * P, float(rng.uniform(0, 2 * np.pi)), f0, f1, T)
    s *= np.sqrt(P / np.mean(np.abs(s) ** 2))
    info.update(f_cw=F_J, cw_ratio=r)
    return s, info


def noise(rng):
    return np.sqrt(NOISE_POWER / 2) * (rng.standard_normal((M, K)) + 1j * rng.standard_normal((M, K)))


def quantize(X, bits, rms_fraction=0.25):
    levels = 2 ** (bits - 1)
    out = np.empty_like(X)
    for m in range(X.shape[0]):
        step = np.sqrt(np.mean(np.abs(X[m]) ** 2) / 2) / rms_fraction / levels
        q = lambda v: np.clip(np.floor(v / step) + 0.5, -levels + 0.5, levels - 0.5) * step  # noqa: E731
        out[m] = q(X[m].real) + 1j * q(X[m].imag)
    return out


def scenario_seed(seed, idx):
    return int(np.random.SeedSequence([seed, 2, idx]).generate_state(1)[0])


# ---------------------------------------------------------------- scenarios
def baseline_scenario(idx, seed, jnr_range=(0.0, 60.0)):
    rng = np.random.default_rng(seed)
    jtype = JAMMER_TYPES[idx % 3]
    theta = float(rng.uniform(0.0, 360.0))
    jnr_db = float(rng.uniform(*jnr_range))
    s, info = random_jammer(jtype, jnr_db, rng)
    X_J = np.outer(steering_vector(theta), s)
    X_N = noise(rng)
    return X_J, X_N, s, theta, dict(scenario_id=idx + 1, seed=seed, effect="none", **info)


def challenge_scenario(idx, seed):
    rng = np.random.default_rng(seed)
    effect = EFFECTS[idx % len(EFFECTS)]
    jtype = JAMMER_TYPES[(idx // len(EFFECTS)) % 3]
    theta = float(rng.uniform(0.0, 360.0))
    if effect == "near_ref":
        theta = float(rng.uniform(-5.0, 5.0) % 360.0)
    jnr_db = float(rng.uniform(70.0, 90.0) if effect in ("adc8", "strong") else rng.uniform(10.0, 60.0))
    s, info = random_jammer(jtype, jnr_db, rng)
    extra = dict(theta_start=np.nan, theta_end=np.nan, gain_err_db=0.0, phase_err_deg=0.0, adc_bits=np.nan)
    if effect == "moving":
        drift = float(rng.choice([-1, 1]) * rng.uniform(10.0, 40.0))
        ang = theta - drift / 2 + drift * np.arange(K) / (K - 1)
        X_J = steering_vector(ang) * s[None, :]
        extra.update(theta_start=float(ang[0] % 360), theta_end=float(ang[-1] % 360))
    else:
        X_J = np.outer(steering_vector(theta), s)
    X_N = noise(rng)
    if effect == "mismatch":
        extra.update(gain_err_db=1.0, phase_err_deg=10.0)
        g = 10 ** (rng.normal(0, 1.0, M) / 20) * np.exp(1j * np.deg2rad(rng.normal(0, 10.0, M)))
        X_J, X_N = g[:, None] * X_J, g[:, None] * X_N
    if effect == "adc8":
        extra["adc_bits"] = 8
        X_N = quantize(X_J + X_N, 8) - X_J
    return X_J, X_N, s, theta % 360.0, dict(scenario_id=idx + 1, seed=seed, effect=effect, **info, **extra)


# ---------------------------------------------------------------- files
def save_scenario(out, name, X_J, X_N, s, theta, meta):
    os.makedirs(os.path.join(out, "inference"), exist_ok=True)
    os.makedirs(os.path.join(out, "ground_truth"), exist_ok=True)
    X = (X_J + X_N).astype(np.complex64)
    np.savez_compressed(os.path.join(out, "inference", name + ".npz"), X=X, fs=np.float64(FS),
                        antenna_positions=antenna_positions(), wavelength=np.float64(WAVELENGTH),
                        scenario_id=np.int64(meta["scenario_id"]))
    md = {k: (np.str_(v) if isinstance(v, str) else np.int64(v) if k in ("scenario_id", "seed") else np.float64(v))
          for k, v in meta.items()}
    np.savez_compressed(os.path.join(out, "ground_truth", name + ".npz"), X_J=X_J.astype(np.complex64),
                        X_N=X_N.astype(np.complex64), s_J=s.astype(np.complex64), theta_J=np.float64(theta), **md)


def generate_dataset(out="2B_baseline", n=1000, seed=None, team="2B", challenge=False, jnr_min=0.0, jnr_max=60.0):
    seed = (223 if challenge else 222) if seed is None else seed
    rows = []
    for i in range(n):
        s_seed = scenario_seed(seed, i)
        if challenge:
            X_J, X_N, s, theta, meta = challenge_scenario(i, s_seed)
            name = f"{team}C_{i + 1:04d}"
        else:
            X_J, X_N, s, theta, meta = baseline_scenario(i, s_seed, (jnr_min, jnr_max))
            name = f"{team}_{i + 1:04d}"
        save_scenario(out, name, X_J, X_N, s, theta, meta)
        rows.append({k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in meta.items()}
                    | {"file": name, "theta_J": theta})
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(dataset=f"Team {team} {'challenge' if challenge else 'baseline'} dataset (Baseline v1.0)",
                       fs=FS, K=K, M=M, f_rf=F_RF, wavelength=WAVELENGTH, seed=seed, n=n, scenarios=rows), fh, indent=1)
    print(f"Generated {n} {'challenge' if challenge else 'baseline'} scenarios in '{out}'")


def check_dir(folder):
    bad = 0
    files = sorted(glob.glob(os.path.join(folder, "inference", "*.npz")))
    for f in files:
        g = os.path.join(folder, "ground_truth", os.path.basename(f))
        d = dict(np.load(f))
        d.update(dict(np.load(g)))
        errs = []
        for k, shp in {"X": (M, K), "X_J": (M, K), "X_N": (M, K), "s_J": (K,), "antenna_positions": (M, 2)}.items():
            if d[k].shape != shp:
                errs.append(f"{k} shape {d[k].shape}")
        if np.max(np.abs(d["antenna_positions"] - antenna_positions())) > 1e-9:
            errs.append("antenna positions / order")
        X, XJ, XN = (d[k].astype(complex) for k in ("X", "X_J", "X_N"))
        if np.linalg.norm(X - XJ - XN) / np.linalg.norm(X) > 1e-5:
            errs.append("X != X_J + X_N")
        if errs:
            bad += 1
            print(f"[ERROR] {os.path.basename(f)}: {'; '.join(errs)}")
    print(f"Checked {len(files)} files: {bad} with errors")
    return bad == 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="CRPA anti-jamming dataset generator, team 2B (Baseline v1.0)")
    ap.add_argument("--out", default="2B_baseline", help="output folder")
    ap.add_argument("--n", type=int, default=1000, help="number of scenarios")
    ap.add_argument("--seed", type=int, default=None, help="random seed (default 222 baseline, 223 challenge)")
    ap.add_argument("--team", default="2B", help="file name prefix")
    ap.add_argument("--challenge", action="store_true", help="upgraded dataset with one effect per scenario")
    ap.add_argument("--jnr-min", type=float, default=0.0, help="baseline: minimum JNR in dB")
    ap.add_argument("--jnr-max", type=float, default=60.0, help="baseline: maximum JNR in dB")
    ap.add_argument("--check", metavar="FOLDER", help="only validate an existing dataset folder")
    a, _ = ap.parse_known_args(argv)
    if a.check:
        raise SystemExit(0 if check_dir(a.check) else 1)
    generate_dataset(a.out, a.n, a.seed, a.team, a.challenge, a.jnr_min, a.jnr_max)


if __name__ == "__main__":
    main()
