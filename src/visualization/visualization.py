import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.evaluator import report


NAMES = report.NAMES
COLORS = report.COLORS
ANGLES = report.ANGLES
ANTENNAS = report.ANTENNAS
ARTIFACT_ROOT = report.ARTIFACT_ROOT


def pattern_db(w, positions, wavelength):
    theta = np.deg2rad(ANGLES)
    steering = np.exp(
        -2j * np.pi / wavelength
        * (
            np.outer(np.cos(theta), positions[:, 0])
            + np.outer(np.sin(theta), positions[:, 1])
        )
    )
    p = np.abs(steering @ w.conj())
    return np.maximum(
        20 * np.log10(np.maximum(p / p.max(), 1e-12)),
        -140
    )


def spectrum_db(x):
    return 20 * np.log10(
        np.abs(np.fft.fftshift(np.fft.fft(x))) / len(x) + 1e-12
    )


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def scenario_artifacts(dataset, waveform, scenario):
    out = ARTIFACT_ROOT / dataset / waveform / scenario
    out.mkdir(parents=True, exist_ok=True)

    inf, gt, meta = report.load_scenario(
        Path("data") / dataset, waveform, scenario
    )

    X = inf["X"]
    pos = inf["antenna_positions"]
    wl = float(inf["wavelength"])
    fs = float(inf["fs"])
    theta = float(gt["theta_J"])

    runs = report.run_algorithms(inf)
    metrics = {
        name: report.evaluate(inf, gt, result["w"])
        for name, result in runs.items()
    }

    t = np.arange(200) / fs * 1e6
    freq = (
        np.fft.fftshift(np.fft.fftfreq(X.shape[1], 1 / fs))
        / 1e3
    )

    # 01. Array geometry
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.scatter(*(pos / wl).T, s=120, zorder=3)

    for name, (x, y) in zip(ANTENNAS, pos / wl):
        ax.annotate(
            name,
            (x, y),
            textcoords="offset points",
            xytext=(8, 8)
        )

    for angle, color, label in (
        (0, "#2ca02c", "Look 0°"),
        (theta, "#d62728", f"Jammer {theta:.1f}°")
    ):
        tip = 1.2 * np.array([
            np.cos(np.deg2rad(angle)),
            np.sin(np.deg2rad(angle))
        ])
        ax.annotate(
            "",
            tip,
            (0, 0),
            arrowprops=dict(
                arrowstyle="->",
                color=color,
                lw=2
            )
        )
        ax.text(
            *(tip * 1.05),
            label,
            color=color,
            ha="center"
        )

    ax.set(
        xlim=(-1.6, 1.6),
        ylim=(-1.6, 1.6),
        aspect="equal",
        xlabel="x (λ)",
        ylabel="y (λ)",
        title="UCA 4 antennas"
    )
    save(fig, out / "01_array_geometry.png")

    # 02. Received signals
    fig, axes = plt.subplots(
        4, 1,
        figsize=(8, 7),
        sharex=True
    )

    for ax, x, name in zip(axes, X, ANTENNAS):
        ax.plot(t, x[:200].real, lw=.9)
        ax.set_ylabel(name)

    axes[0].set_title("Received signals (real part)")
    axes[-1].set_xlabel("Time (µs)")
    save(fig, out / "02_received_signals.png")

    # 03. Input spectra
    fig, ax = plt.subplots(figsize=(8, 4))

    for x, name in zip(X, ANTENNAS):
        ax.plot(
            freq,
            spectrum_db(x),
            lw=.8,
            label=name
        )

    ax.set(
        xlabel="Frequency (kHz)",
        ylabel="dB",
        title="Input spectra"
    )
    ax.legend()
    save(fig, out / "03_input_spectra.png")

    # 04. Covariance matrix
    R = X @ X.conj().T / X.shape[1]

    fig, ax = plt.subplots(figsize=(5, 4.5))
    fig.colorbar(ax.imshow(np.abs(R), cmap="viridis"))

    for (i, j), value in np.ndenumerate(np.abs(R)):
        ax.text(
            j,
            i,
            f"{value:.1f}",
            ha="center",
            va="center",
            color="w",
            fontsize=8
        )

    ax.set(
        xticks=range(4),
        yticks=range(4),
        xticklabels=ANTENNAS,
        yticklabels=ANTENNAS,
        title="Covariance matrix |R|"
    )
    save(fig, out / "04_covariance_matrix.png")

    # 05. Beam patterns
    fig, axes = plt.subplots(
        1, 2,
        figsize=(13, 4.5)
    )

    axes[0].plot(
        ANGLES,
        pattern_db(np.ones(4, dtype=complex), pos, wl),
        "--",
        c="gray",
        label="Before (uniform)"
    )

    for (name, result), color in zip(runs.items(), COLORS):
        pattern = pattern_db(result["w"], pos, wl)

        axes[0].plot(
            ANGLES,
            pattern,
            c=color,
            label=name
        )

        axes[1].plot(
            ANGLES,
            pattern,
            c=color,
            label=(
                f"{name}: "
                f"null {metrics[name]['null_depth_db']:.1f} dB"
            )
        )

    axes[1].axvline(
        theta,
        c="red",
        lw=1,
        label=f"Jammer AoA = {theta:.1f}°"
    )
    axes[1].axvline(
        0,
        c="teal",
        ls=":",
        label="Reference 0°"
    )

    for ax, title in zip(
        axes,
        ("Before and after beamforming", "After beamforming")
    ):
        ax.set(
            xlim=(0, 360),
            ylim=(-140, 5),
            xlabel="Angle (deg)",
            ylabel="Normalized beam pattern (dB)",
            title=title,
            xticks=range(0, 361, 45)
        )
        ax.legend(
            fontsize=8,
            loc="lower center"
        )

    save(fig, out / "05_beam_patterns.png")

    # 06. Complex weights
    fig, axes = plt.subplots(
        1, 2,
        figsize=(10, 4)
    )

    for k, ((name, result), color) in enumerate(
        zip(runs.items(), COLORS)
    ):
        axes[0].bar(
            np.arange(4) + k * .38,
            np.abs(result["w"]),
            .38,
            color=color,
            label=name
        )

        axes[1].bar(
            np.arange(4) + k * .38,
            np.rad2deg(np.angle(result["w"])),
            .38,
            color=color
        )

    for ax, title in zip(
        axes,
        ("|w|", "Phase (deg)")
    ):
        ax.set(
            title=title,
            xticks=np.arange(4) + .19,
            xticklabels=ANTENNAS
        )

    axes[0].legend(fontsize=8)
    save(fig, out / "06_complex_weights.png")

    # 07. Beamformed output
    fig, axes = plt.subplots(
        2, 1,
        figsize=(8, 6)
    )

    axes[0].plot(
        t,
        X[0, :200].real,
        c="gray",
        lw=.8,
        label="Input A1"
    )

    for (name, result), color in zip(runs.items(), COLORS):
        axes[0].plot(
            t,
            result["y"][:200].real,
            c=color,
            lw=.9,
            label=name
        )

        axes[1].plot(
            freq,
            spectrum_db(result["y"]),
            c=color,
            lw=.8,
            label=name
        )

    axes[0].set(
        xlabel="Time (µs)",
        title="Beamformed output (real part)"
    )

    axes[1].set(
        xlabel="Frequency (kHz)",
        ylabel="dB",
        title="Output spectrum"
    )

    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    save(fig, out / "07_beamformed_output.png")

    # 08. Evaluation metrics
    keys = [
        ("jammer_suppression_db", "Jammer suppression (dB)"),
        ("inr_improvement_db", "INR improvement (dB)"),
        ("null_depth_db", "Null depth (dB)"),
        ("output_sinr_db", "Output SINR (dB)"),
        ("look_gain_db", "Look-direction gain (dB)")
    ]

    keys = [
        (key, label)
        for key, label in keys
        if np.isfinite(metrics[NAMES[0]][key])
    ]

    fig, ax = plt.subplots(figsize=(8, 4.5))

    for k, (name, color) in enumerate(zip(NAMES, COLORS)):
        values = [
            metrics[name][key]
            for key, _ in keys
        ]

        ax.barh(
            np.arange(len(keys)) + k * .38,
            values,
            .38,
            color=color,
            label=name
        )

        for y, value in enumerate(values):
            ax.text(
                value,
                y + k * .38,
                f" {value:.1f}",
                va="center",
                fontsize=8
            )

    ax.set(
        yticks=np.arange(len(keys)) + .19,
        yticklabels=[label for _, label in keys],
        title="Metrics (higher is better)"
    )
    ax.legend(fontsize=8)
    save(fig, out / "08_metrics.png")

    # Save evaluation results
    skip = (
        "computational_complexity",
        "angles",
        "beam_pattern_before",
        "beam_pattern_after",
        "reference_response"
    )

    clean = lambda value: (
        float(value)
        if np.isfinite(value)
        else None
    )

    result = {
        "dataset": dataset,
        "waveform": waveform,
        "scenario": scenario,
        "metadata": meta,
        "algorithms": {
            name: {
                "diagonal_loading": runs[name]["loading"],
                "metrics": {
                    key: clean(value)
                    for key, value in metrics[name].items()
                    if key not in skip
                }
            }
            for name in NAMES
        }
    }

    (out / "evaluation.json").write_text(
        json.dumps(result, indent=2)
    )

    (ARTIFACT_ROOT.parent / "README.md").write_text(
        "# Artifacts\n\n"
        "`scenarios/<dataset>/<WAVEFORM>/<scenario>/`: "
        "01_array_geometry, 02_received_signals, "
        "03_input_spectra, 04_covariance_matrix, "
        "05_beam_patterns, 06_complex_weights, "
        "07_beamformed_output, 08_metrics (.png) "
        "và evaluation.json.\n"
    )

    return sorted(
        path.as_posix()
        for path in out.iterdir()
    )


def summary_figure(df, path):
    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 5)
    )

    waves = sorted(df.waveform.unique())

    for k, (name, color) in enumerate(zip(NAMES, COLORS)):
        data = df[df.algorithm == name]

        axes[0].scatter(
            data.input_inr_db,
            data.output_inr_db,
            s=10,
            alpha=.6,
            c=color,
            label=name
        )

        axes[1].boxplot(
            [
                data[data.waveform == wave].inr_improvement_db
                for wave in waves
            ],
            positions=np.arange(len(waves)) * 3 + k,
            widths=.8,
            patch_artist=True,
            boxprops=dict(
                facecolor=color,
                alpha=.6
            )
        )

    axes[0].axhline(0, c="red")

    axes[0].set(
        xlabel="Input INR (dB)",
        ylabel="Output INR (dB)",
        title="Input INR vs output INR (all scenarios)"
    )
    axes[0].legend()

    axes[1].set(
        xticks=np.arange(len(waves)) * 3 + .5,
        xticklabels=waves,
        ylabel="INR improvement (dB)",
        title="INR improvement by jammer type"
    )

    save(fig, path)