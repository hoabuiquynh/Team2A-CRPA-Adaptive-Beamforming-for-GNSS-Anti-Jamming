import numpy as np

from src.array.antenna_array import steering_vector

GAIN_SIGMA = 0.10
PHASE_SIGMA_DEG = 5.0


def add_desired_signal(snr_db, doa_offset_deg, seed, shape):
    if snr_db is None:
        return np.zeros(shape, dtype=np.complex64)
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), 7]))
    M, K = shape
    s = np.sqrt(10 ** (snr_db / 10) / 2) * (rng.standard_normal(K) + 1j * rng.standard_normal(K))
    error = (1 + GAIN_SIGMA * rng.standard_normal(M)) * np.exp(1j * np.deg2rad(PHASE_SIGMA_DEG) * rng.standard_normal(M))
    a = steering_vector(doa_offset_deg) * error
    return (a[:, None] * s[None, :]).astype(np.complex64)