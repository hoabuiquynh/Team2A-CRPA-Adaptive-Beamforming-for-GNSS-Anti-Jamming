import numpy as np

from src.array.antenna_array import steering_vector

NUM_ANTENNAS = 4

FS = 1e6                 
JAMMER_FREQ = 100e3      

NUM_SAMPLES = 1024       
JAMMER_ANGLE = 60        

NOISE_POWER = 1.0        
JNR_DB = 20              

RANDOM_SEED = 42

def generate_jammer(num_samples, fs, frequency,
                    jammer_power, rng):

    """
    Sinh tín hiệu jammer dạng sóng mang phức (CW).

    s[n] = sqrt(Pj) * exp(j*2*pi*f*n/Fs + j*phase)
    """

    n = np.arange(num_samples)

    # Pha ban đầu ngẫu nhiên
    initial_phase = rng.uniform(0, 2 * np.pi)

    jammer = np.sqrt(jammer_power) * np.exp(
        1j * (
            2 * np.pi * frequency * n / fs
            + initial_phase
        )
    )

    return jammer

def generate_awgn(num_antennas, num_samples,
                  noise_power, rng):

    """
    Sinh nhiễu Gaussian phức độc lập tại mỗi anten.

    E[|n|^2] = noise_power

    Phần thực và ảo có phương sai noise_power / 2.
    """

    real_part = rng.normal(
        0,
        np.sqrt(noise_power / 2),
        (num_antennas, num_samples)
    )

    imaginary_part = rng.normal(
        0,
        np.sqrt(noise_power / 2),
        (num_antennas, num_samples)
    )

    noise = real_part + 1j * imaginary_part

    return noise

def generate_received_data():

    rng = np.random.default_rng(RANDOM_SEED)

    # Tính công suất jammer từ JNR
    jammer_power = NOISE_POWER * 10**(JNR_DB / 10)

    # Steering vector của jammer
    a_jammer = steering_vector(JAMMER_ANGLE)

    # Sinh tín hiệu jammer
    jammer_signal = generate_jammer(
        NUM_SAMPLES,
        FS,
        JAMMER_FREQ,
        jammer_power,
        rng
    )

    # Sinh AWGN độc lập tại 4 anten
    noise = generate_awgn(
        NUM_ANTENNAS,
        NUM_SAMPLES,
        NOISE_POWER,
        rng
    )

    # Tín hiệu jammer tại từng anten
    jammer_received = (
        a_jammer[:, np.newaxis] * jammer_signal[np.newaxis, :]
    )

    # Tín hiệu tổng thu được
    X = jammer_received + noise

    return X, jammer_signal, jammer_received, noise

if __name__ == "__main__":

    X, jammer, jammer_received, noise = (
        generate_received_data()
    )

    print("THÔNG SỐ DATA GENERATOR:")

    print(f"Số anten: {NUM_ANTENNAS}")
    print(f"Số mẫu: {NUM_SAMPLES}")
    print(f"Tần số lấy mẫu: {FS / 1e6:.2f} MHz")
    print(f"Tần số jammer: {JAMMER_FREQ / 1e3:.2f} kHz")
    print(f"Góc jammer: {JAMMER_ANGLE} độ")
    print(f"JNR: {JNR_DB} dB")

    print("\nKÍCH THƯỚC DỮ LIỆU:")

    print(f"X shape: {X.shape}")
    print(f"Jammer shape: {jammer.shape}")
    print(f"Noise shape: {noise.shape}")

    print("\nCÔNG SUẤT TÍN HIỆU:")

    for i in range(NUM_ANTENNAS):

        jammer_power_measured = np.mean(
            np.abs(jammer_received[i])**2
        )

        noise_power_measured = np.mean(
            np.abs(noise[i])**2
        )

        received_power = np.mean(
            np.abs(X[i])**2
        )

        print(f"\nAnten {i + 1}:")
        print(
            f"  Công suất Jammer: {jammer_power_measured:.4f}"
        )
        print(
            f"  Công suất nhiễu: {noise_power_measured:.4f}"
        )
        print(
            f"  Công suất nhận được: {received_power:.4f}"
        )