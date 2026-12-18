import numpy as np


def generate_chirp(
    num_samples=1024,
    fs=1e6,
    center_frequency=100e3,
    bandwidth=100e3,
    amplitude=1.0,
    phase=0.0,
):
    t = np.arange(num_samples) / fs
    start_frequency = center_frequency - bandwidth / 2
    sweep_rate = bandwidth / (num_samples / fs)

    phase_signal = 2 * np.pi * (
        start_frequency * t + 0.5 * sweep_rate * t**2
    ) + phase

    signal = amplitude * np.exp(1j * phase_signal)

    return signal.astype(np.complex64)