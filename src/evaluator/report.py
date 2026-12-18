import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.algorithm.advanced.beamformer import apply_beamformer as advanced
from src.algorithm.baseline.beamformer import apply_beamformer as baseline
from src.evaluator.performance import evaluate_performance

NAMES = ("Baseline MVDR", "Advanced Robust MVDR")
COLORS = ("#1f77b4", "#2ca02c")
ANGLES = np.arange(0, 360, 0.1)
ARTIFACT_ROOT = Path("artifacts/scenarios")
ANTENNAS = [f"A{i + 1}" for i in range(4)]


def load_scenario(data_root, waveform, scenario):
    base = Path(data_root) / waveform
    with np.load(base / "inference" / f"{scenario}.npz") as d:
        inference = {k: d[k] for k in d.files}
    with np.load(base / "ground_truth" / f"{scenario}.npz") as g:
        truth = {k: g[k] for k in g.files}
    return inference, truth, json.loads((base / "metadata" / f"{scenario}.json").read_text())


def run_algorithms(inf):
    X, positions, wavelength = inf["X"], inf["antenna_positions"], float(inf["wavelength"])
    y_b, w_b = baseline(X, antenna_positions=positions, wavelength=wavelength)
    y_a, w_a, loading = advanced(X, positions, wavelength)
    return {NAMES[0]: dict(w=w_b, y=y_b, loading=None), NAMES[1]: dict(w=w_a, y=y_a, loading=float(loading))}


def evaluate(inf, gt, w):
    return evaluate_performance(w, gt["X_J"], gt["X_N"], float(gt["theta_J"]),
                                inf["antenna_positions"], float(inf["wavelength"]), X_D=gt.get("X_D"))


def pattern_db(w, positions, wavelength):
    theta = np.deg2rad(ANGLES)
    steering = np.exp(-2j * np.pi / wavelength * (np.outer(np.cos(theta), positions[:, 0]) + np.outer(np.sin(theta), positions[:, 1])))
    p = np.abs(steering @ w.conj())
    return np.maximum(20 * np.log10(np.maximum(p / p.max(), 1e-12)), -140)


def spectrum_db(x):
    return 20 * np.log10(np.abs(np.fft.fftshift(np.fft.fft(x))) / len(x) + 1e-12)


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def scenario_artifacts(dataset, waveform, scenario):
    out = ARTIFACT_ROOT / dataset / waveform / scenario
    out.mkdir(parents=True, exist_ok=True)
    inf, gt, meta = load_scenario(Path("data") / dataset, waveform, scenario)
    X, pos, wl, fs = inf["X"], inf["antenna_positions"], float(inf["wavelength"]), float(inf["fs"])
    theta = float(gt["theta_J"])
    runs = run_algorithms(inf)
    metrics = {n: evaluate(inf, gt, r["w"]) for n, r in runs.items()}
    t = np.arange(200) / fs * 1e6
    freq = np.fft.fftshift(np.fft.fftfreq(X.shape[1], 1 / fs)) / 1e3

    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.scatter(*(pos / wl).T, s=120, zorder=3)
    for name, (x, y) in zip(ANTENNAS, pos / wl):
        ax.annotate(name, (x, y), textcoords="offset points", xytext=(8, 8))
    for angle, color, label in ((0, "#2ca02c", "Look 0°"), (theta, "#d62728", f"Jammer {theta:.1f}°")):
        tip = 1.2 * np.array([np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))])
        ax.annotate("", tip, (0, 0), arrowprops=dict(arrowstyle="->", color=color, lw=2))
        ax.text(*(tip * 1.05), label, color=color, ha="center")
    ax.set(xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect="equal", xlabel="x (λ)", ylabel="y (λ)", title="UCA 4 antennas")
    save(fig, out / "01_array_geometry.png")

    fig, axes = plt.subplots(4, 1, figsize=(8, 7), sharex=True)
    for a, x, name in zip(axes, X, ANTENNAS):
        a.plot(t, x[:200].real, lw=.9)
        a.set_ylabel(name)
    axes[0].set_title("Received signals (real part)")
    axes[-1].set_xlabel("Time (µs)")
    save(fig, out / "02_received_signals.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    for x, name in zip(X, ANTENNAS):
        ax.plot(freq, spectrum_db(x), lw=.8, label=name)
    ax.set(xlabel="Frequency (kHz)", ylabel="dB", title="Input spectra")
    ax.legend()
    save(fig, out / "03_input_spectra.png")

    R = X @ X.conj().T / X.shape[1]
    fig, ax = plt.subplots(figsize=(5, 4.5))
    fig.colorbar(ax.imshow(np.abs(R), cmap="viridis"))
    for (i, j), v in np.ndenumerate(np.abs(R)):
        ax.text(j, i, f"{v:.1f}", ha="center", va="center", color="w", fontsize=8)
    ax.set(xticks=range(4), yticks=range(4), xticklabels=ANTENNAS, yticklabels=ANTENNAS, title="Covariance matrix |R|")
    save(fig, out / "04_covariance_matrix.png")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    axes[0].plot(ANGLES, pattern_db(np.ones(4, dtype=complex), pos, wl), "--", c="gray", label="Before (uniform)")
    for (name, r), c in zip(runs.items(), COLORS):
        pattern = pattern_db(r["w"], pos, wl)
        axes[0].plot(ANGLES, pattern, c=c, label=name)
        axes[1].plot(ANGLES, pattern, c=c, label=f"{name}: null {metrics[name]['null_depth_db']:.1f} dB")
    axes[1].axvline(theta, c="red", lw=1, label=f"Jammer AoA = {theta:.1f}°")
    axes[1].axvline(0, c="teal", ls=":", label="Reference 0°")
    for a, title in zip(axes, ("Before and after beamforming", "After beamforming")):
        a.set(xlim=(0, 360), ylim=(-140, 5), xlabel="Angle (deg)", ylabel="Normalized beam pattern (dB)", title=title, xticks=range(0, 361, 45))
        a.legend(fontsize=8, loc="lower center")
    save(fig, out / "05_beam_patterns.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for k, ((name, r), c) in enumerate(zip(runs.items(), COLORS)):
        axes[0].bar(np.arange(4) + k * .38, np.abs(r["w"]), .38, color=c, label=name)
        axes[1].bar(np.arange(4) + k * .38, np.rad2deg(np.angle(r["w"])), .38, color=c)
    for a, title in zip(axes, ("|w|", "Phase (deg)")):
        a.set(title=title, xticks=np.arange(4) + .19, xticklabels=ANTENNAS)
    axes[0].legend(fontsize=8)
    save(fig, out / "06_complex_weights.png")

    fig, axes = plt.subplots(2, 1, figsize=(8, 6))
    axes[0].plot(t, X[0, :200].real, c="gray", lw=.8, label="Input A1")
    for (name, r), c in zip(runs.items(), COLORS):
        axes[0].plot(t, r["y"][:200].real, c=c, lw=.9, label=name)
        axes[1].plot(freq, spectrum_db(r["y"]), c=c, lw=.8, label=name)
    axes[0].set(xlabel="Time (µs)", title="Beamformed output (real part)")
    axes[1].set(xlabel="Frequency (kHz)", ylabel="dB", title="Output spectrum")
    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    save(fig, out / "07_beamformed_output.png")

    keys = [("jammer_suppression_db", "Jammer suppression (dB)"), ("inr_improvement_db", "INR improvement (dB)"),
            ("null_depth_db", "Null depth (dB)"), ("output_sinr_db", "Output SINR (dB)"), ("look_gain_db", "Look-direction gain (dB)")]
    keys = [(k, label) for k, label in keys if np.isfinite(metrics[NAMES[0]][k])]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for k, (name, c) in enumerate(zip(NAMES, COLORS)):
        values = [metrics[name][key] for key, _ in keys]
        ax.barh(np.arange(len(keys)) + k * .38, values, .38, color=c, label=name)
        for y, v in enumerate(values):
            ax.text(v, y + k * .38, f" {v:.1f}", va="center", fontsize=8)
    ax.set(yticks=np.arange(len(keys)) + .19, yticklabels=[label for _, label in keys], title="Metrics (higher is better)")
    ax.legend(fontsize=8)
    save(fig, out / "08_metrics.png")

    skip = ("computational_complexity", "angles", "beam_pattern_before", "beam_pattern_after", "reference_response")
    clean = lambda v: float(v) if np.isfinite(v) else None
    result = {"dataset": dataset, "waveform": waveform, "scenario": scenario, "metadata": meta, "algorithms": {
        n: {"diagonal_loading": runs[n]["loading"], "metrics": {k: clean(v) for k, v in metrics[n].items() if k not in skip}} for n in NAMES}}
    (out / "evaluation.json").write_text(json.dumps(result, indent=2))
    (ARTIFACT_ROOT.parent / "README.md").write_text(
        "# Artifacts\n\n`scenarios/<dataset>/<WAVEFORM>/<scenario>/`: 01_array_geometry, 02_received_signals, 03_input_spectra, "
        "04_covariance_matrix, 05_beam_patterns, 06_complex_weights, 07_beamformed_output, 08_metrics (.png) và evaluation.json.\n")
    return sorted(p.as_posix() for p in out.iterdir())


def summary_figure(df, path):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    waves = sorted(df.waveform.unique())
    for k, (name, c) in enumerate(zip(NAMES, COLORS)):
        d = df[df.algorithm == name]
        axes[0].scatter(d.input_inr_db, d.output_inr_db, s=10, alpha=.6, c=c, label=name)
        axes[1].boxplot([d[d.waveform == w].inr_improvement_db for w in waves], positions=np.arange(len(waves)) * 3 + k,
                        widths=.8, patch_artist=True, boxprops=dict(facecolor=c, alpha=.6))
    axes[0].axhline(0, c="red")
    axes[0].set(xlabel="Input INR (dB)", ylabel="Output INR (dB)", title="Input INR vs output INR (all scenarios)")
    axes[0].legend()
    axes[1].set(xticks=np.arange(len(waves)) * 3 + .5, xticklabels=waves, ylabel="INR improvement (dB)", title="INR improvement by jammer type")
    save(fig, path)


def format_report(df, dataset, metrics):
    line = "-" * 100
    fmt = dict(index=False, float_format=lambda v: f"{v:.4g}")
    text = [line, "CRPA Adaptive Beamforming for GNSS Anti-Jamming - Evaluation",
            f"Dataset: {dataset} | Scenarios: {len(df) // 2} | M = 4 | K = 1024 | fs = 1 MHz | f_RF = 1575.42 MHz | Reference direction: 0 deg",
            "Evaluation weights: w_eval = w / ||w||_2", line]
    for name in NAMES:
        d = df[df.algorithm == name]
        text += [f"\n[{name}]", "1. Power table (linear)",
                 d[["waveform", "scenario", "theta_j", "jammer_input_power", "noise_input_power", "jammer_output_power", "noise_output_power"]].head(10).to_string(**fmt),
                 "\n2. Evaluation metrics", d[["scenario", *metrics, "status"]].head(10).to_string(**fmt),
                 "\n3. Summary over all scenarios", d[metrics].agg(["mean", "median", "min", "max"]).T.to_string(float_format="{:.2f}".format),
                 "\n4. Summary by jammer type (median)", d.groupby("waveform")[metrics].median().T.to_string(float_format="{:.2f}".format),
                 "\n5. Computational complexity: O(M^2 K + M^3 + G M), G = 360",
                 f"\n6. Status: PASS {(d.status == 'PASS').sum()} / FAILED {(d.status != 'PASS').sum()} (PASS: Output INR <= 0 dB)"]
    text += ["\nComparison (mean over all scenarios)", df.groupby("algorithm")[metrics].mean().T.to_string(float_format="{:.3f}".format), line]
    return "\n".join(text)