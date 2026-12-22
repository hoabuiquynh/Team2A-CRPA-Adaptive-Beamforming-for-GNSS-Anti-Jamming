import numpy as np


def adaptive_diagonal_loading(R, max_condition_number=1000.0):
    eigenvalues = np.linalg.eigvalsh(R)

    lambda_min = max(eigenvalues[0], 0.0)
    lambda_max = eigenvalues[-1]

    loading = max(
        0.0,
        (lambda_max - max_condition_number * lambda_min)
        / (max_condition_number - 1)
    )

    R_loaded = R + loading * np.eye(R.shape[0], dtype=R.dtype)

    return R_loaded, loading