from src.algorithm.advanced.robust_mvdr import calculate_robust_mvdr_weights


def apply_beamformer(X, antenna_positions, wavelength):
    weights, loading = calculate_robust_mvdr_weights(
        X,
        antenna_positions,
        wavelength
    )

    output = weights.conj() @ X

    return output, weights, loading