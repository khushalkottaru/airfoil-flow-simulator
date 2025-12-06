'''Main file for the program.'''
import numpy as np
import time
import geometry as geo
import physics as phys
import solver as solv
import visual as vis

# Terminal Facing
print("-----------------------------------------------------------------------------------------")
print("NACA AIRFOIL SIMULATOR v2.5")


def get_parameter(prompt, default, param_type, min_val=None, max_val=None):
    """
    Get and validate a parameter from user input.

    Args:
        prompt: Message to display to user
        default: Default value if user enters nothing
        param_type: Type to convert input to (int, float, str)
        min_val: Minimum acceptable value (optional)
        max_val: Maximum acceptable value (optional)

    Returns:
        Validated parameter value
    """
    while True:
        user_input = input(prompt + "\n >>> ")
        if user_input == "":
            return default

        try:
            value = param_type(user_input)
            if min_val is not None and value < min_val:
                print(f"Value must be at least {min_val}. Try again.")
                continue
            if max_val is not None and value > max_val:
                print(f"Value must be at most {max_val}. Try again.")
                continue
            return value
        except ValueError:
            print(
                f"Invalid input. Please enter a valid {param_type.__name__}.")


try:
    user_naca_number = input(
        "Please enter the desired 4 digit NACA airfoil number: \n >>> ")
    naca_number = 2412 if user_naca_number == "" else str(user_naca_number)

    chord_length = get_parameter(
        "Please enter the desired length of your chord (m):", 1, float, min_val=0.1)

    freestream_velocity = get_parameter(
        "How fast is the airflow relative to the airfoil (m/s)?", 10.0, float, min_val=0.1)

    angle_of_attack = get_parameter(
        "What is the angle of attack (deg)?", 0.0, float, min_val=-90, max_val=90)

    num_points = get_parameter(
        "How many points would you like the simulation to generate?", 100, int, min_val=10, max_val=500)

    print("...")
    time.sleep(2)
    print(
        f"Readback parameters: NACA > {naca_number}, chord length > {chord_length} m, freestream velocity > {freestream_velocity} m/s, AOA > {angle_of_attack} deg., # of points > {num_points}. ")
    print("...")
    time.sleep(2)

    print("Calculating vortex panel method...")
    time.sleep(0.5)

    # Get x and y lists for upper + lower surface
    xu, yu, xl, yl = geo.generate_coords(
        naca_number, num_points=num_points, c=chord_length)

    # Define the panels for the airfoil
    panels = phys.define_panels(xu, yu, xl, yl)

    #  Terminal facing
    print(f"Simulating {len(panels)} panels...")
    time.sleep(0.5)

    print("Calculating aerodynamics...")
    time.sleep(0.5)

    # This builds the massive "Influence Matrix" (A) and the "Wind Vector" (b)
    # Equation: [A] * [gamma] = [b]
    A, b = solv.build_influence_matrix(
        panels, freestream_velocity, angle_of_attack)

    # We ask Numpy to solve the system of equations for 'gamma' (vortex strength)
    gamma = np.linalg.solve(A, b)

    # Put the answers back into the panel objects so we can use them later
    for i, panel in enumerate(panels):
        panel.gamma = gamma[i]

    solv.calculate_cp(panels, freestream_velocity, angle_of_attack)

    print("Generating flow visualization (may take a moment)...")
    time.sleep(0.5)

    #  Create a dynamic grid: we want to start 0.5c before the nose and end 0.5c after the tail
    x_start = -0.5 * chord_length
    x_end = 1.5 * chord_length
    y_span = 1.0 * chord_length

    grid_size = int(100 * chord_length)
    x_vals = np.linspace(x_start, x_end, grid_size)
    y_vals = np.linspace(-y_span, y_span, grid_size)
    X, Y = np.meshgrid(x_vals, y_vals)

    # Calculate the Flow Physics
    u, v, cp = solv.calculate_flow_field(
        panels, freestream_velocity, angle_of_attack, X, Y)

    print("-----------------------------------------------------------------------------------------")
    print("Simulation Successful! Vortex strengths calculated.")
    time.sleep(0.5)

    vis.plot_flow_field(X, Y, u, v, cp, xu, yu, xl, yl)

except Exception as e:
    print("-----------------------------------------------------------------------------------------")
    print("An error occurred during simulation. Please check your inputs and try again.")
    print(f"Error: {str(e)}")
    print("-----------------------------------------------------------------------------------------")
