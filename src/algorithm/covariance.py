import numpy as np

from src.data_generator.data_generator import generate_received_data


def calculate_covariance(X):

    if X.ndim != 2:
        raise ValueError("X phải là ma trận 2 chiều.")

    # Lấy số anten và số mẫu từ kích thước X
    num_antennas, num_samples = X.shape

    if num_samples == 0:
        raise ValueError("Số mẫu phải lớn hơn 0.")

    # Tính ma trận hiệp phương sai
    Rxx = (X @ X.conj().T) / num_samples

    return Rxx

def check_covariance(Rxx):
    """
    Kiểm tra các tính chất cơ bản của ma trận hiệp phương sai.
    """

    print("\nKIỂM TRA MA TRẬN HIỆP PHƯƠNG SAI:")

    print(f"Kích thước: {Rxx.shape}")

    # Kiểm tra tính Hermitian
    is_hermitian = np.allclose(Rxx, Rxx.conj().T)

    print(f"Ma trận Hermitian: {is_hermitian}")

    # Tính các trị riêng
    eigenvalues = np.linalg.eigvalsh(Rxx)

    print("\nCÁC TRỊ RIÊNG:")

    for i, value in enumerate(eigenvalues):
        print(f"Lambda {i + 1}: {value:.6f}")

    # Kiểm tra bán xác định dương
    is_positive_semidefinite = np.all(eigenvalues >= -1e-9)

    print(
        f"Ma trận bán xác định dương: "
        f"{is_positive_semidefinite}"
    )

    return eigenvalues


if __name__ == "__main__":

    # Sinh dữ liệu từ Data Generator
    X, jammer, jammer_received, noise = (
        generate_received_data()
    )

    print("COVARIANCE MATRIX")

    print(f"\nKích thước dữ liệu X: {X.shape}")

    # Tính ma trận hiệp phương sai
    Rxx = calculate_covariance(X)

    # Hiển thị ma trận
    print("\nMA TRẬN HIỆP PHƯƠNG SAI Rxx:")

    print(np.array2string(
        Rxx,
        precision=4,
        suppress_small=True
    ))

    # Hiển thị công suất trung bình tại từng anten
    print("\nCÔNG SUẤT TRUNG BÌNH TẠI CÁC ANTEN:")

    for i in range(Rxx.shape[0]):
        print(
            f"Anten {i + 1}: "
            f"{Rxx[i, i].real:.4f}"
        )

    # Kiểm tra ma trận
    eigenvalues = check_covariance(Rxx)
