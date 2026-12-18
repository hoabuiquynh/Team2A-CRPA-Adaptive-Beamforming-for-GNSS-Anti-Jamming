import numpy as np

from src.algorithm.common.covariance import estimate_covariance
from src.algorithm.advanced.diagonal_loading import adaptive_diagonal_loading
from src.array.antenna_array import steering_vector


def calculate_robust_mvdr_weights(X, antenna_positions, wavelength):
    R = estimate_covariance(X)

    R_loaded, loading = adaptive_diagonal_loading(R)

    a = steering_vector(
        0,
        antenna_positions=antenna_positions,
        wavelength=wavelength
    )

    R_inv_a = np.linalg.solve(R_loaded, a)

    weights = R_inv_a / (a.conj().T @ R_inv_a)

    return weights, loading