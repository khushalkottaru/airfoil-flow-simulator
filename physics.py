'''The physics for the votex panel method.'''
import numpy as np
import math

# Define Panels


class Panel:
    """
    A single line segment representing part of the airfoil surface.
    """

    def __init__(self, xa, ya, xb, yb):
        # Endpoints
        self.xa, self.ya = xa, ya  # Start point
        self.xb, self.yb = xb, yb  # End point

        # Control Point (The center of the panel)
        # We enforce the "No Penetration" condition exactly at this point.
        self.xc = (xa + xb) / 2
        self.yc = (ya + yb) / 2

        # Length of the panel
        self.length = math.sqrt((xb - xa)**2 + (yb - ya)**2)

        # Orientation (Angle relative to the X-axis)
        # Using math.atan2 ensures we get the correct quadrant
        self.beta = math.atan2((yb - ya), (xb - xa))

        # Vortex Strength (Gamma)
        # This is what we will eventually solve for
        self.gamma = 0

        # Coefficient of Pressure (Cp)
        # This is the final answer we want to graph
        self.cp = 0

    def __repr__(self):
        return f"Panel(xc={self.xc:.3f}, yc={self.yc:.3f}, len={self.length:.3f})"


def define_panels(xu, yu, xl, yl):
    """
    Converts upper/lower coordinate arrays into a list of Panel objects.
    """
    # Stitch the coordinates into a single circle for solver.py
    # Order for stitching: Trailing Edge -> Bottom -> Leading Edge -> Top -> Trailing Edge
    # We flip the Lower arrays so they go from TE to LE
    x_ends = np.concatenate((np.flip(xl), xu[1:]))
    y_ends = np.concatenate((np.flip(yl), yu[1:]))

    # Create the Panels
    panels = []
    for i in range(len(x_ends) - 1):
        panel = Panel(x_ends[i], y_ends[i], x_ends[i+1], y_ends[i+1])
        panels.append(panel)

    return panels

# Make sure air flows only tangential to the airfoil

# Calculate how much each panel pushes on another

# Calculate "vortex strength" that satisfies no-penetration condition
