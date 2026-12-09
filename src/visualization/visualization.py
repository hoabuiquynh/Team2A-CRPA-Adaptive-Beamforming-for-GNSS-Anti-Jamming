import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

from src.data_generator.data_generator import generate_received_data
from src.algorithm.covariance import calculate_covariance
from src.algorithm.mvdr import (
    LOOK_ANGLE,
    JAMMER_ANGLE,
    calculate_mvdr_weights
)
from src.array.antenna_array import steering_vector


def calculate_beam_pattern(w, angles):
    """
    Tính đáp ứng dàn anten tại nhiều góc.

    w: trọng số MVDR
    angles: danh sách góc tính bằng độ

    Returns
    -------
    response_db: đáp ứng theo dB
    """

    response_db = []

    for angle in angles:

        # Steering vector tại góc đang xét
        a = steering_vector(angle)

        # Đáp ứng phức: w^H * a(theta)
        response = np.vdot(w, a)

        # Đổi độ lớn đáp ứng sang dB
        response_magnitude = abs(response)

        # Tránh log10(0)
        response_magnitude = max(
            response_magnitude, 1e-6
        )

        response_db.append(
            20 * np.log10(response_magnitude)
        )

    return np.array(response_db)


def plot_beam_pattern(angles, response_db):

    # Chuyển góc từ độ sang radian
    angles_rad = np.deg2rad(angles)

    # Tạo đồ thị polar
    fig, ax = plt.subplots(
        figsize=(9, 9),
        subplot_kw={"projection": "polar"}
    )

    # Vẽ beam pattern
    ax.plot(
        angles_rad,
        response_db,
        linewidth=2,
        label="MVDR Beam Pattern"
    )

    # Đánh dấu hướng tham chiếu
    look_db = np.interp(
        LOOK_ANGLE, angles, response_db
    )

    ax.scatter(
        np.deg2rad(LOOK_ANGLE),
        look_db,
        color="green",
        s=80,
        label=f"Look Direction ({LOOK_ANGLE} deg)",
        zorder=5
    )

    # Đánh dấu hướng jammer
    jammer_db = np.interp(
        JAMMER_ANGLE, angles, response_db
    )

    ax.scatter(
        np.deg2rad(JAMMER_ANGLE),
        jammer_db,
        color="red",
        s=80,
        label=f"Jammer Direction ({JAMMER_ANGLE} deg)",
        zorder=5
    )

    # Quy ước góc: 0 độ ở trục +X,
    # Tăng ngược chiều kim đồng hồ
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)

    # Giới hạn trục đáp ứng từ -60 đến 0 dB
    ax.set_ylim(-60, 0)

    ax.set_title(
        "MVDR Adaptive Beamforming Pattern\n"
        "4 Antennas - 1 Jammer",
        pad=25
    )

    ax.set_rlabel_position(135)
    ax.grid(True)
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(1.05, 0)
    )

    plt.tight_layout()

    # Lưu hình kết quả
    output_dir = Path("reports/baseline_results")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "mvdr_beam_pattern.png"

    plt.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()


if __name__ == "__main__":

    print("MVDR BEAM PATTERN VISUALIZATION")

    # Sinh dữ liệu
    X, jammer, jammer_received, noise = (
        generate_received_data()
    )

    # Tính covariance
    Rxx = calculate_covariance(X)

    # Steering vector hướng tham chiếu
    a_look = steering_vector(LOOK_ANGLE)

    # Tính trọng số MVDR
    w, R_loaded, loading_factor = (
        calculate_mvdr_weights(Rxx, a_look)
    )

    # Khảo sát từ 0 đến 360 độ
    angles = np.linspace(0, 360, 1441)

    response_db = calculate_beam_pattern(
        w, angles
    )

    # Hiển thị đáp ứng tại hai hướng
    look_index = np.argmin(
        np.abs(angles - LOOK_ANGLE)
    )

    jammer_index = np.argmin(
        np.abs(angles - JAMMER_ANGLE)
    )

    print("\nKẾT QUẢ BEAM PATTERN:")

    print(
        f"Đáp ứng tại hướng tham chiếu "
        f"{LOOK_ANGLE} độ: "
        f"{response_db[look_index]:.4f} dB"
    )

    print(
        f"Đáp ứng tại hướng jammer "
        f"{JAMMER_ANGLE} độ: "
        f"{response_db[jammer_index]:.4f} dB"
    )

    print(
        f"Đáp ứng lớn nhất: "
        f"{np.max(response_db):.4f} dB"
    )

    # Vẽ đồ thị
    plot_beam_pattern(angles, response_db)