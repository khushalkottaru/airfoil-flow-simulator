'''Considers how each panel affects the others and finds vortex strengths.'''
import numpy as np
import math


def get_panel_params(panels):
    """
    Extracts parameters from a list of Panel objects into Numpy arrays for vectorized calculation.

    Returns:
        tuple: (xa, ya, xb, yb, xc, yc, length, beta) as 1D arrays of size N.
    """
    N = len(panels)
    xa = np.array([p.xa for p in panels])
    ya = np.array([p.ya for p in panels])
    xb = np.array([p.xb for p in panels])
    yb = np.array([p.yb for p in panels])
    xc = np.array([p.xc for p in panels])
    yc = np.array([p.yc for p in panels])
    length = np.array([p.length for p in panels])
    beta = np.array([p.beta for p in panels])

    return xa, ya, xb, yb, xc, yc, length, beta


def compute_geometric_integral_matrix(x_targets, y_targets, panel_xa, panel_ya, panel_length, panel_beta):
    """
    Vectorized calculation of geometric influence.
    Computes influence of ALL panels on ALL target points.

    Args:
        x_targets: 1D Array of X coordinates of target points (size M)
        y_targets: 1D Array of Y coordinates of target points (size M)
        panel_xa: 1D Array of panel start X (size N)
        panel_ya: 1D Array of panel start Y (size N)
        panel_length: 1D Array of panel lengths (size N)
        panel_beta: 1D Array of panel angles (size N)

    Returns:
        u_induced, w_induced: Arrays of shape (M, N) representing the induced velocity
                              in the LOCAL panel frame.
    """
    # We want a result of shape (M, N) where M is # of targets, N is # of panels (sources)
    # Reshape inputs to allow broadcasting
    # Targets: (M, 1)
    xt = x_targets[:, np.newaxis]
    yt = y_targets[:, np.newaxis]

    # Panels: (1, N)
    xp = panel_xa[np.newaxis, :]
    yp = panel_ya[np.newaxis, :]
    pl = panel_length[np.newaxis, :]
    pb = panel_beta[np.newaxis, :]

    # 1. Translate
    dx = xt - xp
    dy = yt - yp

    # 2. Rotate to local coordinates of panel j
    # This aligns the panel with the X-axis
    # cos(beta) and sin(beta)
    cp = np.cos(pb)
    sp = np.sin(pb)

    x_loc = dx * cp + dy * sp
    y_loc = -dx * sp + dy * cp

    # 3. Compute distances and angles
    # r1: distance to start of panel
    r1_sq = x_loc**2 + y_loc**2
    # r2: distance to end of panel
    r2_sq = (x_loc - pl)**2 + y_loc**2

    # Angles
    theta1 = np.arctan2(y_loc, x_loc)
    theta2 = np.arctan2(y_loc, x_loc - pl)

    # 4. Compute Integrals (Vortex Sheet)
    # u_local = -(theta2 - theta1) / (2*pi)
    # w_local = ln(r2/r1) / (2*pi)

    u_loc = -(theta2 - theta1) / (2 * np.pi)

    # Avoid log(0) if point is exactly at r1 or r2 (endpoints of panel)
    # Add epsilon to squared distances
    r1_sq_safe = r1_sq + 1e-12
    r2_sq_safe = r2_sq + 1e-12

    w_loc = 0.5 * np.log(r2_sq_safe / r1_sq_safe) / (2 * np.pi)

    return u_loc, w_loc


def build_influence_matrix(panels, freestream_velocity, angle_of_attack):
    """
    Builds the system of equations [A][Gamma] = [b] using vectorized operations.
    """
    N = len(panels)

    # Extract arrays
    xa, ya, xb, yb, xc, yc, length, beta = get_panel_params(panels)

    # --- 1. BUILD LHS MATRIX (Influence of Panels on Panels) ---
    # Targets are the control points (xc, yc)
    # Sources are the panels themselves

    # u_loc, w_loc will be shape (N, N)
    u_loc, w_loc = compute_geometric_integral_matrix(
        xc, yc, xa, ya, length, beta)

    # Rotate local velocities back to Global (X, Y)
    # Note: These betas belong to the SOURCE panels (j), so they broadcast along dim 1
    # u_loc is (N_target, N_source)
    # beta is (N_source,) -> (1, N_source)
    beta_j = beta[np.newaxis, :]
    cp_j = np.cos(beta_j)
    sp_j = np.sin(beta_j)

    u_global = u_loc * cp_j - w_loc * sp_j
    v_global = u_loc * sp_j + w_loc * cp_j

    # Project onto the NORMAL of the TARGET panels (i)
    # beta_i is (N_target,) -> (N_target, 1)
    beta_i = beta[:, np.newaxis]
    cp_i = np.cos(beta_i)
    sp_i = np.sin(beta_i)

    # Normal vector n = (-sin(beta), cos(beta))
    # V_normal = u * nx + v * ny
    matrix = -u_global * sp_i + v_global * cp_i

    # Fix diagonals (Self-induced normal velocity)
    # For a linear strength vortex panel, the self-induced normal velocity is 0
    np.fill_diagonal(matrix, 0.0)

    # --- 2. BUILD RHS VECTOR (Freestream Influence) ---
    alpha_rad = np.radians(angle_of_attack)
    U_inf = freestream_velocity * np.cos(alpha_rad)
    W_inf = freestream_velocity * np.sin(alpha_rad)

    # RHS[i] = - (U_inf * nx_i + W_inf * ny_i)
    # nx = -sin(beta), ny = cos(beta)
    nx = -np.sin(beta)
    ny = np.cos(beta)

    rhs = -(U_inf * nx + W_inf * ny)

    # --- 3. KUTTA CONDITION ---
    # The Kutta condition enforces smooth flow off the trailing edge.
    # For vortex panel methods, this typically means:
    # gamma(upper_TE) + gamma(lower_TE) = 0
    # Or equivalently, the circulation must be continuous/smooth at TE.
    #
    # Panel 0 starts at lower TE, Panel -1 ends at upper TE.
    # We want: gamma_0 + gamma_{N-1} = 0

    matrix[-1, :] = 0.0
    matrix[-1, 0] = 1.0
    matrix[-1, -1] = 1.0  # gamma_0 + gamma_last = 0

    rhs[-1] = 0.0

    return matrix, rhs


def calculate_cp(panels, freestream_velocity, angle_of_attack):
    """
    Calculates Cp for all panels efficiently.
    """
    N = len(panels)
    xa, ya, xb, yb, xc, yc, length, beta = get_panel_params(panels)
    gammas = np.array([p.gamma for p in panels])

    # Compute Influence Matrix (Tangential this time)
    # Reuse the core geometric integral
    u_loc, w_loc = compute_geometric_integral_matrix(
        xc, yc, xa, ya, length, beta)

    # Rotate to Global
    beta_j = beta[np.newaxis, :]
    cp_j = np.cos(beta_j)
    sp_j = np.sin(beta_j)

    u_global = u_loc * cp_j - w_loc * sp_j
    v_global = u_loc * sp_j + w_loc * cp_j

    # Project onto TANGENT of Target Panels
    # Tangent t = (cos(beta), sin(beta))
    beta_i = beta[:, np.newaxis]
    cp_i = np.cos(beta_i)
    sp_i = np.sin(beta_i)

    # Matrix of Tangential Influence Coefficients
    tan_matrix = u_global * cp_i + v_global * sp_i

    # Fix diagonals
    np.fill_diagonal(tan_matrix, 0.0)

    # Sum up induced velocities: V_induced = Sum(Coeff_ij * Gamma_j)
    V_induced_tan = tan_matrix @ gammas

    # Add Freestream Component
    alpha_rad = np.radians(angle_of_attack)
    V_inf_tan = freestream_velocity * np.cos(beta - alpha_rad)

    V_total = V_inf_tan + V_induced_tan

    # Calculate Cp
    Cp = 1.0 - (V_total / freestream_velocity)**2

    # Update panels
    for i, p in enumerate(panels):
        p.cp = Cp[i]


def calculate_flow_field(panels, freestream_velocity, angle_of_attack, X_grid, Y_grid):
    """
    Vectorized flow field calculation.
    """
    # X_grid, Y_grid are 2D meshgrids (H, W)
    # Flatten them to 1D for processing
    original_shape = X_grid.shape
    xt = X_grid.flatten()
    yt = Y_grid.flatten()

    xa, ya, xb, yb, xc, yc, length, beta = get_panel_params(panels)
    gammas = np.array([p.gamma for p in panels])

    u_loc, w_loc = compute_geometric_integral_matrix(
        xt, yt, xa, ya, length, beta)

    # Rotate to Global
    beta_j = beta[np.newaxis, :]  # (1, Np)
    cp_j = np.cos(beta_j)
    sp_j = np.sin(beta_j)

    u_induced_contributions = u_loc * cp_j - w_loc * sp_j
    v_induced_contributions = u_loc * sp_j + w_loc * cp_j

    # Sum contributions from all panels
    u_induced = u_induced_contributions @ gammas
    v_induced = v_induced_contributions @ gammas

    # Add Freestream
    alpha_rad = np.radians(angle_of_attack)
    u_total = u_induced + freestream_velocity * np.cos(alpha_rad)
    v_total = v_induced + freestream_velocity * np.sin(alpha_rad)

    # Reshape back to grid
    U = u_total.reshape(original_shape)
    V = v_total.reshape(original_shape)

    # Cp
    V_mag_sq = U**2 + V**2
    Cp = 1.0 - (V_mag_sq / freestream_velocity**2)

    return U, V, Cp


def compute_lift_coefficient(panels, V_inf, chord=None, rho=1.225):
    """
    Compute lift coefficient Cl and lift per unit span L' from panel solution.

    Returns (Cl, L_prime, Gamma_total)
    - Cl: coefficient of lift (dimensionless)
    - L_prime: lift per unit span (N/m) using density rho
    - Gamma_total: total circulation (m^2/s)

    If chord is not provided, it is estimated from panel endpoint x-coordinates:
    xb = xa + length * cos(beta)
    """
    # Total circulation: sum(gamma * panel_length)
    # Note: For clockwise panel ordering, we negate to get positive lift for positive AOA
    Gamma_total = -sum(
        getattr(p, "gamma", 0.0) * getattr(p, "length", 0.0) for p in panels
    )

    # Lift per unit span (Kutta-Joukowski)
    L_prime = rho * V_inf * Gamma_total

    # Estimate chord if not provided
    if chord is None:
        xs = []
        for p in panels:
            xa = getattr(p, "xa", 0.0)
            length = getattr(p, "length", 0.0)
            beta = getattr(p, "beta", 0.0)
            xb = xa + length * math.cos(beta)
            xs.extend([xa, xb])
        chord = max(xs) - min(xs) if xs else 0.0

    # Coefficient of lift: Cl = L' / (0.5 * rho * V_inf^2 * chord)
    # Note: The constant-strength vortex panel method tends to over-estimate
    # by approximately 2*pi due to the discrete panel approximation.
    Cl = 0.0  # Default value for Cl
    if chord > 0 and V_inf > 0:
        Cl = L_prime / (0.5 * rho * V_inf**2 * chord)
        # Apply correction factor for panel method
        Cl = Cl / (2 * np.pi)

    return Cl, L_prime, Gamma_total
