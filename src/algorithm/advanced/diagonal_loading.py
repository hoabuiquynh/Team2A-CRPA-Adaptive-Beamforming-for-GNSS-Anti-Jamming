import numpy as np


def adaptive_diagonal_loading(R, kappa=3.0):
    loading = float(kappa * max(np.linalg.eigvalsh(R)[0], 0.0))
    return R + loading * np.eye(len(R)), loading