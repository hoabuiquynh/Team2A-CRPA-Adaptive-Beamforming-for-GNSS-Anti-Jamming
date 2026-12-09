import numpy as np

from src.array.antenna_array import steering_vector
from src.data_generator.data_generator import generate_received_data
from src.algorithm.covariance import calculate_covariance

# Hướng tham chiếu: hướng muốn giữ đáp ứng
LOOK_ANGLE = 0

# Hướng jammer
JAMMER_ANGLE = 60


def calculate_mvdr_weights(Rxx, a_look):
    """
    Tính trọng số MVDR.

    Rxx: ma trận hiệp phương sai (M, M)
    a_look: steering vector hướng tham chiếu (M,)
    """

    num_antennas = Rxx.shape[0]

    # Diagonal loading: Cộng một lượng nhỏ vào đường chéo ma trận để tăng độ ổn định khi giải hệ phương trình
    loading_factor = (
        1e-3 * np.trace(Rxx).real / num_antennas
    )

    R_loaded = (
        Rxx + loading_factor * np.eye(num_antennas)
    )

    # Giải hệ phương trình R_loaded * u = a_look
    u = np.linalg.solve(R_loaded, a_look)

    # Chuẩn hóa để đáp ứng hướng tham chiếu bằng 1
    denominator = np.vdot(a_look, u)

    w = u / denominator

    return w, R_loaded, loading_factor


def calculate_array_response(w, angle):
    """
    Tính đáp ứng của dàn anten tại một góc.
    """

    a = steering_vector(angle)

    response = np.vdot(w, a)

    return response


if __name__ == "__main__":

    # Sinh dữ liệu
    X, jammer, jammer_received, noise = (
        generate_received_data()
    )

    print("MVDR ADAPTIVE BEAMFORMING")

    # Tính ma trận hiệp phương sai
    Rxx = calculate_covariance(X)

    # Tạo steering vector hướng tham chiếu
    a_look = steering_vector(LOOK_ANGLE)

    # Tính trọng số MVDR
    w, R_loaded, loading_factor = (
        calculate_mvdr_weights(Rxx, a_look)
    )

    # Tính tín hiệu đầu ra
    # y[n] = w^H * x[n]
    y = np.conj(w) @ X

    # Kiểm tra đáp ứng tại các hướng
    look_response = calculate_array_response(
        w, LOOK_ANGLE
    )

    jammer_response = calculate_array_response(
        w, JAMMER_ANGLE
    )

    # Công suất đầu vào và đầu ra
    input_power = np.mean(np.abs(X[0])**2)
    output_power = np.mean(np.abs(y)**2)

    # Công suất đầu ra lý thuyết
    theoretical_output_power = np.real(
        np.vdot(w, Rxx @ w)
    )

    print("\nTHÔNG SỐ MVDR:")
    print(f"Hướng tham chiếu: {LOOK_ANGLE} degrees")
    print(f"Hướng jammer: {JAMMER_ANGLE} degrees")
    print(f"Diagonal loading: {loading_factor:.6f}")

    print("\nTRỌNG SỐ MVDR:")

    for i, weight in enumerate(w):
        print(
            f"Anten {i + 1}: "
            f"{weight.real:.6f} "
            f"+ j({weight.imag:.6f})"
        )

    print("\nKIỂM TRA ĐÁP ỨNG:")
    print(
        f"Đáp ứng tại hướng tham chiếu: "
        f"{abs(look_response):.8f}"
    )
    print(
        f"Đáp ứng tại hướng jammer: "
        f"{abs(jammer_response):.8f}"
    )

    print("\nCÔNG SUẤT:")
    print(f"Công suất đầu vào anten 1: {input_power:.6f}")
    print(f"Công suất đầu ra MVDR: {output_power:.6f}")
    print(
        f"Công suất đầu ra lý thuyết: "
        f"{theoretical_output_power:.6f}"
    )

    print("\nKIỂM TRA:")
    print(
        "Giữ đáp ứng hướng tham chiếu:",
        np.isclose(abs(look_response), 1.0, atol=1e-6)
    )
    print(
        "Công suất đầu ra khớp lý thuyết:",
        np.isclose(
            output_power,
            theoretical_output_power,
            rtol=1e-6,
            atol=1e-8
        )
    )