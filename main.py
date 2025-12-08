'''Main file for the program.'''
import numpy as np
import geometry as geo
import physics as phys
import solver as solv
import visual as vis

# Terminal Facing
print("-----------------------------------------------------------------------------------------")
print("NACA AIRFOIL SIMULATOR v3.0")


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
        user_input = input(f"{prompt} [Default: {default}]\n >>> ")
        if user_input.strip() == "":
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
    # Get NACA Number
    while True:
        user_naca = input(
            "Enter the 4-digit NACA airfoil number [Default: 2412]: \n >>> ")
        if user_naca.strip() == "":
            naca_number = "2412"
            break

        # Validation
        if len(user_naca.strip()) == 4 and user_naca.strip().isdigit():
            naca_number = user_naca.strip()
            break
        else:
            print("Invalid input. Please enter exactly 4 digits (e.g., 2412, 0012).")

    chord_length = get_parameter(
        "Chord length (m)", 1.0, float, min_val=0.1)

    freestream_velocity = get_parameter(
        "Freestream velocity (m/s)", 10.0, float, min_val=0.1)

    angle_of_attack = get_parameter(
        "Angle of attack (deg)", 0.0, float, min_val=-90, max_val=90)

    num_points = get_parameter(
        "Number of panels (simulation quality)", 100, int, min_val=10, max_val=1000)

    print("\n-----------------------------------------------------------------------------------------")
    print(f"Simulating NACA {naca_number}")
    print(
        f"Chord: {chord_length}m | Velocity: {freestream_velocity}m/s | AOA: {angle_of_attack} deg")
    print("-----------------------------------------------------------------------------------------")

    print("\n[1/4] Generating Geometry...", end="\r")
    # Get x and y lists for upper + lower surface
    xu, yu, xl, yl = geo.generate_coords(
        naca_number, num_points=num_points, c=chord_length)
    print("[1/4] Geometry Generated.   ")

    print("[2/4] Defining Panels...", end="\r")
    # Define the panels for the airfoil
    panels = phys.define_panels(xu, yu, xl, yl)
    print(f"[2/4] Defined {len(panels)} Panels.     ")

    print("[3/4] Solving Aerodynamics (Vectorized)...", end="\r")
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
    print("[3/4] Solution Converged.                 ")

    print("[4/4] Computing Flow Field Visualization...", end="\r")
    #  Create a dynamic grid: we want to start 0.5c before the nose and end 0.5c after the tail
    x_start = -0.5 * chord_length
    x_end = 1.5 * chord_length
    y_span = 1.0 * chord_length

    # Increased resolution slightly as it's faster now
    grid_size = int(150 * chord_length)
    if grid_size < 100:
        grid_size = 100
    if grid_size > 300:
        grid_size = 300  # Cap to avoid hanging on massive coords

    x_vals = np.linspace(x_start, x_end, grid_size)
    y_vals = np.linspace(-y_span, y_span, grid_size)
    X, Y = np.meshgrid(x_vals, y_vals)

    # Calculate the Flow Physics
    u, v, cp = solv.calculate_flow_field(
        panels, freestream_velocity, angle_of_attack, X, Y)
    print("[4/4] Visualization Ready.                 ")

    print("-----------------------------------------------------------------------------------------")
    print("Simulation Successful!")
    print("Opening Plot Window...")

    # Calculate Cl for display (Optional, but nice)
    cl, _, _ = solv.compute_lift_coefficient(
        panels, freestream_velocity, chord=chord_length)
    print(
        f"Estimated Cl: {cl:.4f} (Note: May over-estimate magnitude due to BPM limitations)")

    vis.plot_flow_field(X, Y, u, v, cp, xu, yu, xl, yl, cl)

except Exception as e:
    print("\n-----------------------------------------------------------------------------------------")
    print("An error occurred during simulation.")
    print(f"Error: {str(e)}")
    import traceback
    traceback.print_exc()
    print("-----------------------------------------------------------------------------------------")
