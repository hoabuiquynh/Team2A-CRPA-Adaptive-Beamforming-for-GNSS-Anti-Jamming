import numpy as np

from src.array.antenna_array import WAVELENGTH, get_antenna_positions, steering_vector
from src.data_generator.desired_signal import add_desired_signal
from src.data_generator.noise_generator import generate_noise

FS = 1e6
NUM_ANTENNAS = 4
NUM_SAMPLES = 1024


def build_scenario(s_j, theta_deg, noise_power, noise_seed, seed, desired_snr_db, desired_doa_offset_deg):
    x_j = (steering_vector(theta_deg)[:, None] * s_j[None, :]).astype(np.complex64)
    x_n = generate_noise(NUM_ANTENNAS, NUM_SAMPLES, noise_power, noise_seed)
    x_d = add_desired_signal(desired_snr_db, desired_doa_offset_deg, seed, x_j.shape)
    inference = {
        "X": (x_j + x_n + x_d).astype(np.complex64),
        "fs": np.float32(FS),
        "antenna_positions": get_antenna_positions().astype(np.float32),
        "wavelength": np.float32(WAVELENGTH),
    }
    ground_truth = {"X_J": x_j, "X_N": x_n, "X_D": x_d, "s_J": s_j, "theta_J": np.float32(theta_deg)}
    return inference, ground_truth