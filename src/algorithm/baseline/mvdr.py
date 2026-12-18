import numpy as np

from src.algorithm.common.covariance import estimate_covariance
from src.array.antenna_array import steering_vector


def calculate_mvdr_weights(
    X,
    diagonal_loading=0.01,
    antenna_positions=None,
    wavelength=None
):
    R = estimate_covariance(X)
    R = R + diagonal_loading * np.trace(R).real / R.shape[0] * np.eye(R.shape[0])

    a = steering_vector(
        0,
        antenna_positions=antenna_positions,
        wavelength=wavelength
    )

    R_inv_a = np.linalg.solve(R, a)

    return R_inv_a / (a.conj().T @ R_inv_a)