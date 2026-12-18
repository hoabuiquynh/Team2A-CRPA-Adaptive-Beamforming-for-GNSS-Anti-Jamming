import numpy as np

from src.data_generator.chirp_generator import generate_chirp
from src.data_generator.cw_generator import generate_cw
from src.data_generator.scenario_builder import FS, NUM_SAMPLES, build_scenario

JAMMER_FREQUENCY = 100e3
CENTER_FREQUENCY = 100e3


def generate_composite_scenario(theta_deg=60, jnr_db=20, noise_power=1.0, bandwidth=100e3, seed=42,
                                desired_snr_db=None, desired_doa_offset_deg=0.0):
    rng = np.random.default_rng(seed)
    phase_cw = rng.uniform(0, 2 * np.pi)
    phase_chirp = rng.uniform(0, 2 * np.pi)
    jammer_power = noise_power * 10 ** (jnr_db / 10)
    cw = generate_cw(NUM_SAMPLES, FS, JAMMER_FREQUENCY, 1.0, phase_cw)
    chirp = generate_chirp(NUM_SAMPLES, FS, CENTER_FREQUENCY, bandwidth, 1.0, phase_chirp)
    s_j = cw + chirp
    s_j *= np.sqrt(jammer_power / np.mean(np.abs(s_j) ** 2))
    s_j = s_j.astype(np.complex64)
    inference, ground_truth = build_scenario(s_j, theta_deg, noise_power, seed + 1, seed, desired_snr_db, desired_doa_offset_deg)
    metadata = {
        "scenario_id": 0, "waveform": "Composite", "theta_deg": float(theta_deg), "jnr_db": jnr_db,
        "jammer_power": jammer_power, "noise_power": noise_power, "cw_frequency": JAMMER_FREQUENCY,
        "chirp_center_frequency": CENTER_FREQUENCY, "chirp_bandwidth": bandwidth,
        "sweep_rate": bandwidth / (NUM_SAMPLES / FS), "cw_initial_phase": phase_cw,
        "chirp_initial_phase": phase_chirp, "seed": seed,
        "desired_snr_db": desired_snr_db, "desired_doa_offset_deg": float(desired_doa_offset_deg),
    }
    return inference, ground_truth, metadata