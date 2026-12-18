from src.data_generator.dataset_generator import generate_upgraded_dataset


if __name__ == "__main__":
    generate_upgraded_dataset(
        num_cw=334,
        num_chirp=333,
        num_composite=333,
        seed=2026,
        output_root="data/advanced",
    )