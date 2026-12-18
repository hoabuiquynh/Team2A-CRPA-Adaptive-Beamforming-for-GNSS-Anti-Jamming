import re
from pathlib import Path

import numpy as np

from src.data_generator.chirp_data_generator import generate_chirp_scenario
from src.data_generator.composite_data_generator import generate_composite_scenario
from src.data_generator.cw_data_generator import generate_cw_scenario
from src.data_generator.dataset_saver import save_scenario
from src.data_generator.parameter_sampler import create_jnr_schedule, sample_parameters

GENERATORS = {"CW": generate_cw_scenario, "Chirp": generate_chirp_scenario, "Composite": generate_composite_scenario}


def get_next_scenario_id(output_root):
    ids = [int(m.group(1)) for p in Path(output_root).rglob("scenario_*") if (m := re.fullmatch(r"scenario_(\d+)", p.stem))]
    return max(ids, default=-1) + 1


def save_generated_scenario(waveform, scenario_id, scenario_seed, parameters, output_root):
    inference, ground_truth, metadata = GENERATORS[waveform](**parameters, seed=scenario_seed)
    metadata["scenario_id"] = scenario_id
    save_scenario(inference, ground_truth, metadata, output_root=output_root)


def scenario_seed(seed, scenario_id):
    return int(np.random.SeedSequence([seed, scenario_id]).generate_state(1)[0])


def generate_dataset(num_cw=1, num_chirp=1, num_composite=1, seed=42, output_root="data/tests"):
    scenario_id = get_next_scenario_id(output_root)
    for waveform, count in {"CW": num_cw, "Chirp": num_chirp, "Composite": num_composite}.items():
        for _ in range(count):
            save_generated_scenario(waveform, scenario_id, scenario_seed(seed, scenario_id), {}, output_root)
            scenario_id += 1


def generate_upgraded_dataset(num_cw=334, num_chirp=333, num_composite=333, seed=2026, output_root="data/advanced"):
    if any(Path(output_root).rglob("scenario_*")):
        raise FileExistsError(f"Output directory already contains scenarios: {output_root}")
    counts = {"CW": num_cw, "Chirp": num_chirp, "Composite": num_composite}
    rng = np.random.default_rng(seed)
    jnr_schedule = create_jnr_schedule(sum(counts.values()), rng)
    waveforms = [w for w, count in counts.items() for _ in range(count)]
    rng.shuffle(waveforms)
    scenario_id = get_next_scenario_id(output_root)
    for waveform, jnr_db in zip(waveforms, jnr_schedule):
        parameters = sample_parameters(waveform, rng, jnr_db=jnr_db)
        save_generated_scenario(waveform, scenario_id, scenario_seed(seed, scenario_id), parameters, output_root)
        scenario_id += 1