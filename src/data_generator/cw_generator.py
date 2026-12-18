import numpy as np


def generate_cw(
    num_samples=1024,
    fs=1e6,
    frequency=100e3,
    amplitude=1.0,
    phase=0.0,
):
    t = np.arange(num_samples) / fs

    signal = amplitude * np.exp(
        1j * (2 * np.pi * frequency * t + phase)
    )

    return signal.astype(np.complex64)