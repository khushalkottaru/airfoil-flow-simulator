'''File to plot the shape of the airfoil.'''
import numpy as np
import matplotlib.pyplot as plt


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


def plot_flow_field(x_grid, y_grid, u_grid, v_grid, cp_grid, xu, yu, xl, yl, cl=None):
    """
    Plots the flow field with pressure contours and streamlines.
    """
    # Use a dark style that applies to the entire figure
    with plt.style.context('dark_background'):
        fig, ax = plt.subplots(figsize=(14, 8))

        # Robust scaling: Ignore singularities
        v_min = np.percentile(cp_grid, 5)
        v_max = np.percentile(cp_grid, 95)

        # Ensure Stagnation Point (Cp=1) is included
        if v_max < 1.0:
            v_max = 1.0

        # Clamp extreme values
        if v_min < -5.0:
            v_min = -5.0

        levels = np.linspace(v_min, v_max, 100)

        # Use 'coolwarm' for intuitive pressure visualization:
        # Red = High Pressure (Stagnation), Blue = Low Pressure (Suction)
        cp_plot = ax.contourf(x_grid, y_grid, cp_grid,
                              levels=levels, cmap='seismic', extend='both', zorder=1)

        # Create colorbar with proper styling
        cbar = fig.colorbar(cp_plot, ax=ax, pad=0.02)
        cbar.set_label("Pressure Coefficient (Cp)", fontsize=12, color='white')
        cbar.ax.yaxis.set_tick_params(color='white')
        cbar.outline.set_edgecolor('white')
        plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color='white')

        # Add explicit tick labels
        tick_values = np.arange(np.ceil(v_min), np.floor(v_max) + 1, 1.0)
        if len(tick_values) > 10:
            tick_values = np.arange(np.ceil(v_min), np.floor(v_max) + 1, 2.0)
        if len(tick_values) < 3:
            tick_values = np.linspace(v_min, v_max, 5)

        cbar.set_ticks(tick_values)
        cbar.set_ticklabels([f"{v:.1f}" for v in tick_values])

        # Add pressure meaning annotations
        cbar.ax.text(0.5, 1.05, 'High P', transform=cbar.ax.transAxes,
                     ha='center', va='bottom', fontsize=9, color='white', fontweight='bold')
        cbar.ax.text(0.5, -0.05, 'Low P', transform=cbar.ax.transAxes,
                     ha='center', va='top', fontsize=9, color='white', fontweight='bold')

        # Plot Streamlines
        ax.streamplot(x_grid, y_grid, u_grid, v_grid, color='white',
                      linewidth=0.8, density=2.0, arrowsize=1.0, zorder=2)

        # Overlay the Airfoil
        ax.fill(np.concatenate((xu, xl[::-1])),
                np.concatenate((yu, yl[::-1])), color='black', edgecolor='white', linewidth=2, zorder=3)

        # Add Lift Coefficient Info Box
        if cl is not None:
            info_text = f"Lift Coefficient (Cl): {cl:.4f}"
            ax.text(0.02, 0.95, info_text, transform=ax.transAxes,
                    color='white', fontsize=12,
                    bbox=dict(facecolor='black', alpha=0.8, edgecolor='white', boxstyle='round'))

        ax.set_title("Flow Field & Pressure Distribution",
                     color='white', fontsize=16)
        ax.set_xlabel("X Position (m)", color='white', fontsize=11)
        ax.set_ylabel("Y Position (m)", color='white', fontsize=11)
        ax.set_aspect('equal')

        # Dynamic Limits
        ax.set_xlim(x_grid.min(), x_grid.max())
        ax.set_ylim(y_grid.min(), y_grid.max())

        plt.tight_layout()
        plt.show()
