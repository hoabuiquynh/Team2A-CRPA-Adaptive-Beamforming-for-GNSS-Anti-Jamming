import numpy as np

from src.data_generator.cw_generator import generate_cw
from src.data_generator.scenario_builder import FS, NUM_SAMPLES, build_scenario

JAMMER_FREQUENCY = 100e3


def generate_cw_scenario(theta_deg=60, jnr_db=20, noise_power=1.0, seed=42,
                         desired_snr_db=None, desired_doa_offset_deg=0.0):
    rng = np.random.default_rng(seed)
    jammer_power = noise_power * 10 ** (jnr_db / 10)
    phase = rng.uniform(0, 2 * np.pi)
    s_j = generate_cw(NUM_SAMPLES, FS, JAMMER_FREQUENCY, np.sqrt(jammer_power), phase)
    inference, ground_truth = build_scenario(s_j, theta_deg, noise_power, seed, seed, desired_snr_db, desired_doa_offset_deg)
    metadata = {
        "scenario_id": 0, "waveform": "CW", "theta_deg": float(theta_deg), "jnr_db": jnr_db,
        "jammer_power": jammer_power, "noise_power": noise_power, "jammer_frequency": JAMMER_FREQUENCY,
        "initial_phase": phase, "seed": seed,
        "desired_snr_db": desired_snr_db, "desired_doa_offset_deg": float(desired_doa_offset_deg),
    }
    return inference, ground_truth, metadata