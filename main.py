'''Main file for the program.'''
import numpy as np
import time
import geometry as geo
import physics as phys
import solver as solv
import visual as vis

# Terminal Facing
print("-----------------------------------------------------------------------------------------")
print("NACA AIRFOIL SIMULATOR v2")

user_naca_number = input(
    "Please enter the desired 4 digit NACA airfoil number: \n >>> ")
if user_naca_number == "":
    naca_number = 2412
else:
    naca_number = int(user_naca_number)

user_chord_length = input(
    "Please enter the desired length of your chord (m): \n >>> ")
if user_chord_length == "":
    chord_length = 1
else:
    chord_length = float(user_chord_length)

user_freestream_velocity = input(
    "How fast is the airflow relative to the airfoil (m/s)? \n >>> ")
if user_freestream_velocity == "":
    freestream_velocity = 10.0
else:
    freestream_velocity = float(user_freestream_velocity)

user_angle_of_attack = input("What is the angle of attack (deg)? \n >>> ")
if user_angle_of_attack == "":
    angle_of_attack = 0.0
else:
    angle_of_attack = float(user_angle_of_attack)

user_num_points = input(
    "How many points would you like the simulation to generate? \n >>> ")
if user_num_points == "":
    num_points = 100
else:
    num_points = int(user_num_points)

print("...")
time.sleep(2)
print(f"Readback parameters: NACA > {naca_number}, chord length > {chord_length} m, freestream velocity > {freestream_velocity} m/s, AOA > {angle_of_attack} deg., # of points > {num_points}. ")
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

# Plot!
vis.plot_flow_field(X, Y, u, v, cp, xu, yu, xl, yl)
