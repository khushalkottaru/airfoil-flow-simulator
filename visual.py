'''File to plot the shape of the airfoil.'''
import numpy as np  # Make sure numpy is imported
import matplotlib.pyplot as plt
from geometry import get_naca_params, generate_coords

x_upper, y_upper, x_lower, y_lower = generate_coords(2412)


def plot_airfoil(x_upper, y_upper, x_lower, y_lower):
    plt.figure(figsize=(10, 2))

    # Plot Line 1: Upper Surface
    plt.plot(x_upper, y_upper, 'b-', label='Upper Surface')

    # Plot Line 2: Lower Surface
    plt.plot(x_lower, y_lower, 'r-', label='Lower Surface')

    plt.axis('equal')  # Important to see the actual shape
    plt.grid(True)
    plt.legend()
    plt.show()


def plot_pressure_distribution(panels):
    """
    Plots the Coefficient of Pressure (Cp) vs X.
    Standard aerodynamic plot: Negative Cp is UP.
    """
    # Extract data from panels
    xc = [p.xc for p in panels]
    cp = [p.cp for p in panels]

    plt.figure(figsize=(10, 6))
    plt.plot(xc, cp, 'b-', marker='o', markersize=2, label='Cp Distribution')

    # CRITICAL: Invert the Y-axis!
    # Negative Cp (Suction) should be at the top
    plt.gca().invert_yaxis()

    plt.title("Pressure Distribution (Cp)")
    plt.xlabel("X Coordinate (Chord)")
    plt.ylabel("Coefficient of Pressure (-Cp)")
    plt.grid(True)
    plt.legend()
    plt.show()


def plot_flow_field(x_grid, y_grid, u_grid, v_grid, cp_grid, xu, yu, xl, yl):
    plt.figure(figsize=(12, 6))

    # 1. Plot Pressure Heatmap (Bottom Layer)
    levels = np.linspace(-2.0, 1.0, 50)
    cp_plot = plt.contourf(x_grid, y_grid, cp_grid,
                           levels=levels, cmap='jet', extend='both', zorder=1)
    plt.colorbar(cp_plot, label="Coefficient of Pressure (Cp)")

    # 2. Plot Streamlines (Middle Layer)
    plt.streamplot(x_grid, y_grid, u_grid, v_grid, color='white',
                   linewidth=0.5, density=2.0, arrowsize=1, zorder=2)

    # 3. Overlay the Airfoil (Top Layer)
    # zorder=3 ensures this is drawn ON TOP of the white lines and colors
    plt.fill(np.concatenate((xu, xl[::-1])),
             np.concatenate((yu, yl[::-1])), 'k', zorder=3)

    plt.title("Flow Field & Pressure Distribution")
    plt.axis('equal')
   # Dynamic Limits for the grid
    plt.xlim(x_grid.min(), x_grid.max())
    plt.ylim(y_grid.min(), y_grid.max())
    plt.show()
