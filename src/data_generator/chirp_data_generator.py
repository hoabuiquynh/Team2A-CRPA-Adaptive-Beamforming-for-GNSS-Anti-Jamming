import numpy as np

from src.data_generator.chirp_generator import generate_chirp
from src.data_generator.scenario_builder import FS, NUM_SAMPLES, build_scenario

CENTER_FREQUENCY = 100e3


def generate_chirp_scenario(theta_deg=60, jnr_db=20, noise_power=1.0, bandwidth=100e3, seed=42,
                            desired_snr_db=None, desired_doa_offset_deg=0.0):
    rng = np.random.default_rng(seed)
    jammer_power = noise_power * 10 ** (jnr_db / 10)
    phase = rng.uniform(0, 2 * np.pi)
    s_j = generate_chirp(NUM_SAMPLES, FS, CENTER_FREQUENCY, bandwidth, np.sqrt(jammer_power), phase)
    inference, ground_truth = build_scenario(s_j, theta_deg, noise_power, seed, seed, desired_snr_db, desired_doa_offset_deg)
    metadata = {
        "scenario_id": 0, "waveform": "Chirp", "theta_deg": float(theta_deg), "jnr_db": jnr_db,
        "jammer_power": jammer_power, "noise_power": noise_power, "center_frequency": CENTER_FREQUENCY,
        "bandwidth": bandwidth, "sweep_rate": bandwidth / (NUM_SAMPLES / FS), "initial_phase": phase, "seed": seed,
        "desired_snr_db": desired_snr_db, "desired_doa_offset_deg": float(desired_doa_offset_deg),
    }
    return inference, ground_truth, metadata