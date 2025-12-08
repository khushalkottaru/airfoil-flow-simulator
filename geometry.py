'''Handles math to generate airfoil coordinates.'''
import numpy as np


def get_naca_params(naca_number):
    """
    Parses the 4-digit NACA number to extract airfoil parameters.

    Args:
        naca_number (str or int): The 4-digit NACA number (e.g. '2412').

    Returns:
        tuple: (max_camber, location_max_camber, max_thickness)
            - max_camber: Maximum camber as a fraction of chord.
            - location_max_camber: Location of max camber as a fraction of chord.
            - max_thickness: Maximum thickness as a fraction of chord.
    """
    naca_str = str(naca_number)

    if len(naca_str) != 4 or not naca_str.isdigit():
        raise ValueError("NACA number must be a 4-digit integer.")

    # M: Maximum camber (1st digit)
    # P: Location of maximum camber (2nd digit)
    # XX: Maximum thickness (3rd and 4th digits)

    max_camber = float(naca_str[0]) / 100.0
    location_max_camber = float(naca_str[1]) / 10.0
    max_thickness = float(naca_str[2:]) / 100.0

    return max_camber, location_max_camber, max_thickness


def generate_coords(naca_number, num_points=100, c=1.0):
    """
    Generates the upper and lower surface coordinates for a NACA 4-digit airfoil.

    Args:
        naca_number (str or int): The 4-digit NACA number.
        num_points (int): Number of points to generate for the grid (cosine spacing).
        c (float): Chord length in meters.

    Returns:
        tuple: (x_upper, y_upper, x_lower, y_lower) arrays of coordinates.
    """
    # 1. Get Airfoil Parameters
    max_camber, location_max_camber, max_thickness = get_naca_params(
        naca_number)

    # 2. Setup the Grid (Cosine Spacing for higher density at LE and TE)
    # beta goes from 0 to pi
    beta = np.linspace(0, np.pi, num_points)
    x = (1 - np.cos(beta)) / 2 * c  # Scale by chord length

    # 3. Calculate Thickness Distribution (Uses normalized x/c)
    # Coefficients for NACA 4-digit series thickness distribution
    a0 = 0.2969
    a1 = -0.1260
    a2 = -0.3516
    a3 = 0.2843
    a4 = -0.1015

    xi = x / c  # Normalized x-coordinate (0 to 1)

    # Thickness formula
    # yt = 5 * t * c * [0.2969*sqrt(x) - 0.1260*x - 0.3516*x^2 + 0.2843*x^3 - 0.1015*x^4]
    yt = (5 * max_thickness * c) * (
        a0 * np.sqrt(xi) +
        a1 * xi +
        a2 * xi**2 +
        a3 * xi**3 +
        a4 * xi**4
    )

    # 4. Calculate Camber Line and Gradient
    yc = np.zeros_like(x)
    dyc = np.zeros_like(x)

    # Case 1: Symmetric Airfoil (No Camber) -> simple solution
    if location_max_camber == 0:
        x_upper = x
        y_upper = yt
        x_lower = x
        y_lower = -yt
        return x_upper, y_upper, x_lower, y_lower

    # Case 2: Cambered Airfoil
    # Forward of max camber location (0 <= x <= p*c)
    idx_fwd = xi <= location_max_camber

    # Avoid division by zero if p=0 (handled by symmetric check above, but good for safety)
    p = location_max_camber
    m = max_camber

    # Using the standard NACA camber line equations
    # Forward Camber
    yc[idx_fwd] = (m / p**2) * (2 * p * xi[idx_fwd] - xi[idx_fwd]**2) * c
    dyc[idx_fwd] = (2 * m / p**2) * (p - xi[idx_fwd])

    # Aft Camber (p*c < x <= c)
    idx_aft = xi > location_max_camber
    yc[idx_aft] = (m / (1 - p)**2) * ((1 - 2 * p) + 2 *
                                      p * xi[idx_aft] - xi[idx_aft]**2) * c
    dyc[idx_aft] = (2 * m / (1 - p)**2) * (p - xi[idx_aft])

    # 5. Calculate Upper and Lower Surface Coordinates
    # Theta is the angle of the camber line slope
    theta = np.arctan(dyc)

    x_upper = x - yt * np.sin(theta)
    y_upper = yc + yt * np.cos(theta)

    x_lower = x + yt * np.sin(theta)
    y_lower = yc - yt * np.cos(theta)

    return x_upper, y_upper, x_lower, y_lower
