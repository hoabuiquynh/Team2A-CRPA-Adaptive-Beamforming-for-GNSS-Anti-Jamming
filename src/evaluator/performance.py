import numpy as np

from src.data_generator.data_generator import generate_received_data
from src.algorithm.covariance import calculate_covariance
from src.array.antenna_array import steering_vector
from src.algorithm.mvdr import (
    LOOK_ANGLE,
    JAMMER_ANGLE,
    calculate_mvdr_weights
)


def calculate_power(signal):
    """Tính công suất trung bình của tín hiệu."""
    return np.mean(np.abs(signal) ** 2)


if __name__ == "__main__":

    print("MVDR PERFORMANCE EVALUATION")

    # Sinh dữ liệu
    X, jammer, jammer_received, noise = (
        generate_received_data()
    )

    # Tính covariance và trọng số MVDR
    Rxx = calculate_covariance(X)
    a_look = steering_vector(LOOK_ANGLE)

    w, R_loaded, loading_factor = (
        calculate_mvdr_weights(Rxx, a_look)
    )

    # Tách riêng đầu ra của jammer và noise
    y_jammer = np.conj(w) @ jammer_received
    y_noise = np.conj(w) @ noise

    # Tín hiệu tổng ở đầu ra
    y_total = np.conj(w) @ X

    # Công suất jammer trước và sau xử lý
    jammer_input_power = calculate_power(
        jammer_received[0]
    )

    jammer_output_power = calculate_power(
        y_jammer
    )

    # Công suất noise trước và sau xử lý
    noise_input_power = calculate_power(
        noise[0]
    )

    noise_output_power = calculate_power(
        y_noise
    )

    # Công suất tổng đầu ra
    total_output_power = calculate_power(
        y_total
    )

    # Mức suy giảm jammer
    jammer_suppression_db = 10 * np.log10(
        jammer_input_power / jammer_output_power
    )

    print("\nJAMMER:")
    print(
        f"Jammer input power: "
        f"{jammer_input_power:.8f}"
    )
    print(
        f"Jammer output power: "
        f"{jammer_output_power:.8f}"
    )
    print(
        f"Jammer suppression: "
        f"{jammer_suppression_db:.4f} dB"
    )

    print("\nBACKGROUND NOISE:")
    print(
        f"Noise input power (anten 1): "
        f"{noise_input_power:.8f}"
    )
    print(
        f"Noise output power: "
        f"{noise_output_power:.8f}"
    )

    print("\nTOTAL OUTPUT:")
    print(
        f"Total output power: "
        f"{total_output_power:.8f}"
    )