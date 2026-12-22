import numpy as np

from src.array.antenna_array import steering_vector


def evaluate_performance(w, X_J, X_N, theta_J, antenna_positions, wavelength, X_D=None):
    M, K = X_J.shape
    steer = lambda angle: steering_vector(angle, antenna_positions, wavelength)
    power = lambda x: np.mean(np.abs(x) ** 2)
    w_eval = w / np.linalg.norm(w)

    P_J_in, P_N_in = power(X_J), power(X_N)
    P_J_out = power(w.conj() @ X_J)
    P_N_out = power(w.conj() @ X_N)
    input_inr = 10 * np.log10(P_J_in / P_N_in)
    output_inr = 10 * np.log10(P_J_out / P_N_out)

    angles = np.arange(360)
    steering = np.array([steer(a) for a in angles])
    pattern_before = np.abs(np.ones(M).conj() @ steering.T)
    pattern_after = np.abs(w.conj() @ steering.T)
    null_depth = -20 * np.log10(np.abs(w.conj() @ steer(theta_J)) / pattern_after.max())

    look_gain = 20 * np.log10(max(abs(w_eval.conj() @ steer(0)), 1e-12) / np.sqrt(M))
    output_sinr = sinr_improvement = np.nan
    if X_D is not None and np.any(X_D):
        input_sinr = 10 * np.log10(power(X_D) / (P_J_in + P_N_in))
        output_sinr = 10 * np.log10(
            power(w.conj() @ X_D) / (P_J_out + P_N_out)
        )
        sinr_improvement = output_sinr - input_sinr

    return {
        "output_sinr_db": output_sinr,
        "sinr_improvement_db": sinr_improvement,
        "look_gain_db": look_gain,
        "jammer_suppression_db": 10 * np.log10(P_J_in / P_J_out),
        "input_inr_db": input_inr,
        "output_inr_db": output_inr,
        "inr_improvement_db": input_inr - output_inr,
        "null_depth_db": null_depth,
        "computational_complexity": "O(M^2 K + M^3)",
        "jammer_input_power": P_J_in,
        "jammer_output_power": P_J_out,
        "noise_input_power": P_N_in,
        "noise_output_power": P_N_out,
        "weight_norm": np.linalg.norm(w),
        "reference_response": np.vdot(w, steer(0)),
        "angles": angles,
        "beam_pattern_before": pattern_before / pattern_before.max(),
        "beam_pattern_after": pattern_after / pattern_after.max(),
    }