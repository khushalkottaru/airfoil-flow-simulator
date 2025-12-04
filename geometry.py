'''Handles math to generate airfoil coordinates.'''
import numpy as np


def get_naca_params(naca_number):
    '''Gets information about airfoil from the NACA number.'''

    naca_list = []
    for letter in str(naca_number):
        naca_list.append(letter)

    max_camber = float(naca_list[0])/100
    location_max_camber = float(naca_list[1])/10
    max_thickness = ((10 * float(naca_list[2])) + float(naca_list[3]))/100
    return max_camber, location_max_camber, max_thickness


def generate_coords(naca_number, num_points=100, c=1.0):
    '''Generates the actual x and y arrays for plotting.'''

    # Call get_naca_params() to get variables
    max_camber, location_max_camber, max_thickness = get_naca_params(
        naca_number)

    # Setup the grid (cosine spacing)
    beta = np.linspace(0, np.pi, num_points)
    x = (1 - np.cos(beta)) / 2 * c

    # Calculate thickness of airfoil given x value
    # Coefficients of required formula
    A_0 = 0.2969
    A_1 = 0.1260
    A_2 = 0.3516
    A_3 = 0.2843
    A_4 = 0.1015

    # Create a normalized variable (from 0 to 1) for the math
    xi = x/c

    # Equation broken up into terms (use the normalized variable)
    term1 = A_0 * np.sqrt(xi)
    term2 = -A_1 * xi
    term3 = -A_2 * xi**2
    term4 = A_3 * xi**3
    term5 = -A_4 * xi**4

    # Final equation for thickness (yt)
    yt = (5 * max_thickness * c) * (term1 + term2 + term3 + term4 + term5)

    # Start camber calculation
    yc = np.zeros_like(x)  # Camber line
    dyc = np.zeros_like(x)  # Slope of camber line

    # Only calculate camber if the wing actually HAS camber (p > 0)
    if location_max_camber > 0:
        # Forward of max camber
        idx_fwd = xi <= location_max_camber
        yc[idx_fwd] = (max_camber / location_max_camber**2) * \
                      (2 * location_max_camber *
                       xi[idx_fwd] - xi[idx_fwd]**2) * c

        dyc[idx_fwd] = (2 * max_camber / location_max_camber**2) * \
                       (location_max_camber - xi[idx_fwd])

        # Aft of max camber
        idx_aft = xi > location_max_camber
        yc[idx_aft] = (max_camber / (1 - location_max_camber)**2) * \
                      ((1 - 2 * location_max_camber) + 2 *
                       location_max_camber * xi[idx_aft] - xi[idx_aft]**2) * c

        dyc[idx_aft] = (2 * max_camber / (1 - location_max_camber)**2) * \
                       (location_max_camber - xi[idx_aft])

    # Project the thickness perpendicular to the camber line using simple trigonometry
    # Angle of spine at each point (theta)
    theta = np.arctan(dyc)

    # Upper surface of wing
    x_upper = x - yt * np.sin(theta)
    y_upper = yc + yt * np.cos(theta)

    # Lower surface of wing
    x_lower = x + yt * np.sin(theta)
    y_lower = yc - yt * np.cos(theta)

    # Final 4 lists can be used to graph two seperate lines that make up the airfoil
    return x_upper, y_upper, x_lower, y_lower
