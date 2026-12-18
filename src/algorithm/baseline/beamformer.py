from src.algorithm.baseline.mvdr import calculate_mvdr_weights


def apply_beamformer(
    X,
    diagonal_loading=0.01,
    antenna_positions=None,
    wavelength=None
):
    weights = calculate_mvdr_weights(
        X,
        diagonal_loading=diagonal_loading,
        antenna_positions=antenna_positions,
        wavelength=wavelength
    )

    output = weights.conj() @ X

    return output, weights