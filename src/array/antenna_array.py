import numpy as np

NUM_ANTENNAS = 4
C = 3e8
FREQUENCY = 1575.42e6

WAVELENGTH = C / FREQUENCY
ANTENNA_SPACING = WAVELENGTH / 2
UCA_RADIUS = ANTENNA_SPACING / np.sqrt(2)


def get_antenna_positions():
    angles = np.deg2rad([90, 0, 270, 180])

    x = UCA_RADIUS * np.cos(angles)
    y = UCA_RADIUS * np.sin(angles)

    return np.column_stack((x, y))


def steering_vector(theta_deg, antenna_positions=None, wavelength=None):
    if antenna_positions is None:
        antenna_positions = get_antenna_positions()

    if wavelength is None:
        wavelength = WAVELENGTH

    theta = np.deg2rad(theta_deg)

    phase = -2j * np.pi / wavelength * (
        antenna_positions[:, 0] * np.cos(theta)
        + antenna_positions[:, 1] * np.sin(theta)
    )

    return np.exp(phase)