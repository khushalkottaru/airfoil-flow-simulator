'''Considers how each panel affects the others and finds vortex strengths.'''
import numpy as np
import math


def compute_geometric_integral(panel_i, panel_j):
    """
    Calculates the geometric influence of Panel J on the center of Panel I.

    Ref: Anderson, Fundamentals of Aerodynamics, Section 4.17

    Returns:
        (u, w): Velocity components in the LOCAL reference frame of Panel J.
    """

    # 1. Transform Center of Panel I (xi, yi) to Local Coords of Panel J
    # Translate
    dx = panel_i.xc - panel_j.xa
    dy = panel_i.yc - panel_j.ya

    # Rotate (using panel_j's angle beta)
    # x_loc: Parallel to panel J
    # y_loc: Perpendicular to panel J
    x_loc = dx * math.cos(panel_j.beta) + dy * math.sin(panel_j.beta)
    y_loc = -dx * math.sin(panel_j.beta) + dy * math.cos(panel_j.beta)

    # 2. Compute the Integral Terms (The "Calculus Part")
    # r1: Distance to start of panel J
    # r2: Distance to end of panel J
    r1 = math.sqrt(x_loc**2 + y_loc**2)
    r2 = math.sqrt((x_loc - panel_j.length)**2 + y_loc**2)

    # theta1, theta2: Angles to the endpoints
    theta1 = math.atan2(y_loc, x_loc)
    theta2 = math.atan2(y_loc, x_loc - panel_j.length)

    # 3. Solve the Geometric Integrals (Standard Formulas)
    # These represent the influence of a unit-strength vortex distribution

    # Term 1: Influence of constant term
    # u1 = -(1/2pi) * [ theta2 - theta1 ]
    # w1 = (1/2pi) * [ ln(r2/r1) ]
    u1 = -(theta2 - theta1) / (2 * math.pi)
    w1 = math.log(r2 / r1) / (2 * math.pi)

    # Term 2: Influence of linear term (varying strength)
    # u2 = -(1/2pi) * [ (y/L)*ln(r2/r1) + x/L*(theta2-theta1) - (theta2-theta1) ]
    # w2 = (1/2pi) * [ (y/L)*(theta2-theta1) - (x/L)*ln(r2/r1) + 1 ]
    # Note: These formulas vary slightly depending on your exact formulation (Source vs Vortex).
    # We will stick to the basic Vortex Sheet form for now.

    return u1, w1


def build_influence_matrix(panels, V_inf=10.0, alpha=0.0):
    """
    Builds the system of equations.

    Args:
        panels: List of Panel objects
        V_inf: Freestream speed (m/s)
        alpha: Angle of attack (degrees)
    """
    N = len(panels)
    matrix = np.zeros((N, N))
    rhs = np.zeros(N)

    # Convert alpha to radians
    alpha_rad = math.radians(alpha)

    # Loop over every panel I (The "Target")
    for i, panel_i in enumerate(panels):

        # --- 1. BUILD THE LHS MATRIX (Influence of Panels) ---
        for j, panel_j in enumerate(panels):
            if i == j:
                # Self-induced velocity (limit as z->0)
                # For a constant source panel: 0.5
                # For a constant vortex panel: 0 (tangential), 0.5 (normal jump)
                # We use 0.0 here assuming the integral handles the singularity or we skip it.
                # Strictly speaking, we usually set the diagonal to 0.5 for Source methods.
                # For Vortex methods, the self-induced normal velocity is 0.
                normal_velocity_influence = 1e-6
            else:
                u, w = compute_geometric_integral(panel_i, panel_j)

                # Rotate velocity to Global (X, Y)
                V_x = u * math.cos(panel_j.beta) - w * math.sin(panel_j.beta)
                V_y = u * math.sin(panel_j.beta) + w * math.cos(panel_j.beta)

                # Project onto the NORMAL of panel I
                # Normal vector n_i = (-sin(beta), cos(beta))
                normal_velocity_influence = -V_x * \
                    math.sin(panel_i.beta) + V_y * math.cos(panel_i.beta)

            matrix[i, j] = normal_velocity_influence

        # --- 2. BUILD THE RHS VECTOR (Influence of Wind) ---
        # The panel must cancel out the freestream wind hitting it.
        # Wind vector: (V_inf * cos(alpha), V_inf * sin(alpha))
        U_inf = V_inf * math.cos(alpha_rad)
        W_inf = V_inf * math.sin(alpha_rad)

        # Calculate how much wind is hitting the panel perpendicularly
        # V_normal = U_inf * nx + W_inf * ny
        wind_normal_component = -U_inf * \
            math.sin(panel_i.beta) + W_inf * math.cos(panel_i.beta)

        # We want (Induced + Wind) = 0  =>  Induced = -Wind
        rhs[i] = -wind_normal_component

        # Kutta Condition
        # Zero out the last row of the matrix
        matrix[-1, :] = 0.0

        # Set the coefficients for the first and last panels
        matrix[-1, 0] = 1.0   # Coefficient for Gamma_0 (Top Tail)
        matrix[-1, -1] = -1.0  # Coefficient for Gamma_Last (Bottom Tail)

        # Set the RHS to 0
        rhs[-1] = 0.0
    return matrix, rhs


def calculate_cp(panels, V_inf, alpha):
    """
    Calculates the Tangential Velocity and Cp (coefficient of pressure) for every panel.
    Stores the result inside the panel.cp attribute.
    """
    alpha_rad = math.radians(alpha)

    for i, panel_i in enumerate(panels):
        # 1. Start with the Freestream (Wind) component tangent to the panel
        # V_tan = V_inf * cos(beta - alpha)
        Vt = V_inf * math.cos(panel_i.beta - alpha_rad)

        # 2. Add the Induced Velocity from every other panel
        for j, panel_j in enumerate(panels):
            if i != j:
                # Get the geometric influence (unit strength)
                u, w = compute_geometric_integral(panel_i, panel_j)

                # Rotate local (u,w) to Global (Vx, Vy)
                # (Same math as building the matrix)
                Vx = u * math.cos(panel_j.beta) - w * math.sin(panel_j.beta)
                Vy = u * math.sin(panel_j.beta) + w * math.cos(panel_j.beta)

                # Project Global velocity onto the Tangent of Panel I
                # Tangent Vector = (cos(beta_i), sin(beta_i))
                tangential_influence = Vx * \
                    math.cos(panel_i.beta) + Vy * math.sin(panel_i.beta)

                # Multiply by the actual vortex strength (gamma) and add to total
                Vt += tangential_influence * panel_j.gamma

        # 3. Calculate Bernoulli's Pressure Coefficient
        # Cp = 1 - (V_local / V_inf)^2
        panel_i.cp = 1.0 - (Vt / V_inf)**2


def calculate_flow_field(panels, V_inf, alpha, x_grid, y_grid):
    """
    Calculates velocity (u, v) and pressure (Cp) at every point in a meshgrid.
    """
    alpha_rad = math.radians(alpha)

    # 1. Initialize the grid with Freestream Velocity
    # Every point starts with the wind blowing
    u_grid = np.full_like(x_grid, V_inf * math.cos(alpha_rad))
    v_grid = np.full_like(x_grid, V_inf * math.sin(alpha_rad))

    # 2. Loop through every panel and add its influence to every grid point
    # (This is the slow part: Grid Points x Panels)
    for panel in panels:
        # Vectorized calculations for speed
        # Calculate dx, dy from this panel to ALL grid points
        dx = x_grid - panel.xa
        dy = y_grid - panel.ya

        # Rotate to local panel coordinates
        # We need the sin/cos of the panel's angle
        cp_b = math.cos(panel.beta)
        sp_b = math.sin(panel.beta)

        x_loc = dx * cp_b + dy * sp_b
        y_loc = -dx * sp_b + dy * cp_b

        # Compute distances to endpoints
        r1_sq = x_loc**2 + y_loc**2
        r2_sq = (x_loc - panel.length)**2 + y_loc**2

        # Compute angles
        theta1 = np.arctan2(y_loc, x_loc)
        theta2 = np.arctan2(y_loc, x_loc - panel.length)

        # Compute Velocity Induced by Unit Vortex (Geometric Integral)
        # u_loc = -(theta2 - theta1) / 2pi
        # w_loc = ln(r2/r1) / 2pi
        u_loc = -(theta2 - theta1) / (2 * math.pi)
        w_loc = 0.5 * np.log(r2_sq / (r1_sq + 1e-9)) / \
            (2 * math.pi)  # 1e-9 prevents div/0

        # Rotate back to global coordinates
        u_induced = u_loc * cp_b - w_loc * sp_b
        v_induced = u_loc * sp_b + w_loc * cp_b

        # Multiply by the panel's calculated Gamma and add to total
        u_grid += u_induced * panel.gamma
        v_grid += v_induced * panel.gamma

    # 3. Calculate Cp (Bernoulli)
    V_mag_sq = u_grid**2 + v_grid**2
    cp_grid = 1.0 - (V_mag_sq / V_inf**2)

    return u_grid, v_grid, cp_grid
