from src.data_generator.dataset_generator import generate_dataset


if __name__ == "__main__":
    generate_dataset(
        num_cw=2,
        num_chirp=3,
        num_composite=3,
        seed=42,
        output_root="data/baseline",
    )