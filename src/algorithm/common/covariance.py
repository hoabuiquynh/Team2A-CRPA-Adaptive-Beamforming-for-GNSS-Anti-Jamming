import numpy as np


def estimate_covariance(X):
    K = X.shape[1]
    return (X @ X.conj().T) / K