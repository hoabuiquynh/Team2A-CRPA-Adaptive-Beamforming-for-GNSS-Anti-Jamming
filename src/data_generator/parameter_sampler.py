import numpy as np

JNR_LEVELS = [-5, 0, 5, 10, 15, 20, 25, 30]
NOISE_POWER = 1.0
BANDWIDTH_MIN = 50e3
BANDWIDTH_MAX = 200e3
DESIRED_SNR_LEVELS = [-10, 0, 10]
DESIRED_DOA_OFFSET_DEG = 3.0


def create_jnr_schedule(num_scenarios, rng):
    repeats, remainder = divmod(num_scenarios, len(JNR_LEVELS))
    schedule = JNR_LEVELS * repeats + JNR_LEVELS[:remainder]
    rng.shuffle(schedule)
    return schedule


def sample_parameters(waveform, rng, jnr_db=None):
    if jnr_db is None:
        jnr_db = rng.choice(JNR_LEVELS)
    parameters = {"theta_deg": int(rng.integers(0, 360)), "jnr_db": int(jnr_db), "noise_power": NOISE_POWER}
    if waveform in ("Chirp", "Composite"):
        parameters["bandwidth"] = float(rng.uniform(BANDWIDTH_MIN, BANDWIDTH_MAX))
    parameters["desired_snr_db"] = int(rng.choice(DESIRED_SNR_LEVELS))
    parameters["desired_doa_offset_deg"] = float(rng.uniform(-DESIRED_DOA_OFFSET_DEG, DESIRED_DOA_OFFSET_DEG))
    return parameters