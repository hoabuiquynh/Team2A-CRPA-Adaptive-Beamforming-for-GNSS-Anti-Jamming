import numpy as np


def generate_noise(
    num_antennas=4,
    num_samples=1024,
    noise_power=1.0,
    seed=None,
):
    rng = np.random.default_rng(seed)

    noise = np.sqrt(noise_power / 2) * (
        rng.standard_normal((num_antennas, num_samples))
        + 1j * rng.standard_normal((num_antennas, num_samples))
    )

    return noise.astype(np.complex64)