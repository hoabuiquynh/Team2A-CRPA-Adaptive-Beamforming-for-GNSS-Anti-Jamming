import numpy as np

C = 299792458             
FREQUENCY = 1575.42e6     

WAVELENGTH = C / FREQUENCY
NUM_ANTENNAS = 4

D = WAVELENGTH / 2

RADIUS = D / np.sqrt(2)

def get_antenna_positions():
    # Trả về toạ đọ (x, y) của 4 anten UCA.

    positions = np.array([
        [0, RADIUS],
        [RADIUS, 0],
        [0, -RADIUS],
        [-RADIUS, 0]
    ])

    return positions

def steering_vector(angle_deg):
    """
    Tính steering vector cho sóng đến từ góc angle_deg.

    Góc 0 độ: trục +X
    óc 90 độ: trục +Y
    """

    positions = get_antenna_positions()

    angle_rad = np.deg2rad(angle_deg)

    # Vector hướng sóng trong mô hình 2D
    direction = np.array([
        np.cos(angle_rad),
        np.sin(angle_rad)
    ])

    # Tính độ lệch pha tại từng anten
    phase = (
        -2 * np.pi / WAVELENGTH
        * (positions @ direction)
    )

    # Steering vector
    a = np.exp(1j * phase)

    return a

if __name__ == "__main__":

    positions = get_antenna_positions()

    print("THÔNG SỐ HỆ THỐNG:")
    print(f"Số anten: {NUM_ANTENNAS}")
    print(f"Tần số: {FREQUENCY / 1e6:.2f} MHz")
    print(f"Bước sóng: {WAVELENGTH:.6f} m")
    print(f"Khoảng cách anten: {D:.6f} m")
    print(f"Bán kính UCA: {RADIUS:.6f} m")

    print("\nTOẠ ĐỘ ANTEN:")

    for i, (x, y) in enumerate(positions):
        print(
            f"Anten {i+1}: "
            f"x = {x:.6f} m, y = {y:.6f} m"
        )

    # Thu sóng vector từ góc 60 độ
    jammer_angle = 60

    a = steering_vector(jammer_angle)

    print("\nSTEERING VECTOR:")
    print(f"Góc sóng đến: {jammer_angle} độ")

    for i in range(NUM_ANTENNAS):
        amplitude = np.abs(a[i])
        phase_deg = np.angle(a[i], deg=True)

        print(
            f"Anten {i+1}: "
            f"Độ lớn = {amplitude:.4f}, "
            f"Pha = {phase_deg:.2f} độ"
        )