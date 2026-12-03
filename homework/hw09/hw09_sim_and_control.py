## The template python file for hw09 can be a bit confusing.
## Please feel free to only use whatever makes sense to you and
## delete the rest if you don't find it helpful.

# %% [markdown]
# # Homework 9

# %%
from pathlib import Path

from byu_robomanip import dynamics as dyn
from byu_robomanip.visualization import VizScene
from scipy.integrate import solve_ivp
from scipy.io import loadmat
from matplotlib import pyplot as pl

import numpy as np

# %% [markdown]
# # Problem #1

# %%
# set up model

# defining kinematic parameters for three-link planar robot
dh = [[0, 0, 0.2, 0], [0, 0, 0.2, 0], [0, 0, 0.2, 0]]

joint_type = ["r", "r", "r"]

link_masses = [1, 0.5, 0.3]

# defining three different centers of mass, one for each link
r_coms = [np.array([-0.1, 0, 0]), np.array([-0.1, 0, 0]), np.array([-0.1, 0, 0])]

# all terms except Izz are zero because they don't matter in the
# equations, Ixx, and Iyy are technically non-zero, we just don't
# rotate about those axes so it doesn't matter.
link_inertias = [np.diag([0, 0, 0.1]), np.diag([0, 0, 0.1]), np.diag([0, 0, 0.1])]

# the viscous friction coefficients for B*q_dot are:
B = np.diag([0.8, 0.3, 0.2])  # but you will need to either include
B_flat = [0.8, 0.3, 0.2]
# these in your dynamic arm constructor,
# or just use them as a global variable
# in your EOM function for numerical
# integration.


# Numerical RNE receives physical gravity expressed in frame 0.
arm = dyn.SerialArmDyn(
    dh, jt=joint_type, mass=link_masses, r_com=r_coms, link_inertia=link_inertias, joint_damping=B_flat
)

gravity = np.array([0, -9.81, 0])


# %% [markdown]
# part a) - calculate joint torques here using your RNE, or E-L equations
# %%
script_directory = (
    Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
)
trajectory_path = script_directory / "data" / "desired_accel.mat"
if not trajectory_path.exists():
    trajectory_path = Path.cwd() / "homework" / "hw09" / "data" / "desired_accel.mat"
data = loadmat(trajectory_path)

t = data["t"].squeeze()  # remove singleton dimensions
q = data[
    "q"
]  # probably want to figure out shape of this, relates to axis of np.gradient

# TODO you will need to take the derivative of q to get qd and qdd,
# you can use np.gradient with q and the time vector "t" but you will need
# to specify the axis (0 or 1) that you are taking the gradient along,
# e.g. np.gradient(q, t, axis=)
# print("shape of q= ", q)
qd = np.gradient(q, t, axis = 0)
qdd = np.gradient(qd, t, axis = 0)


if qd is None or qdd is None:
    raise NotImplementedError("Complete the HW09 trajectory derivatives")

# TODO - calc torques for every time step given q, qd, qdd
torque = []
for i in range(len(q)):
    torque_i, _ = arm.rne(q[i], qd[i], qdd[i], g = gravity)
    # print("torque_i = ", torque_i)
    torque.append(torque_i)
torque = np.array(torque)
# print("torque = ", torque)

if torque is None:
    raise NotImplementedError("Complete the HW09 inverse-dynamics torque calculation")

# If you have a vector of all torques called "torque",
# you can use the following code to plot:
pl.figure()
for i in range(arm.n):
    pl.subplot(arm.n, 1, i + 1)
    pl.plot(t, torque[:, i])
    pl.ylabel("joint " + str(i + 1))
pl.xlabel("time (s)")
pl.tight_layout()
pl.show()


# %% [markdown]
# part b) - perform numerical integration as specified in  problem statement


# %%


# these are simplified equations of motion (since we assume that motor torque = 0)
def robot_grav(t, x):
    # TODO - define your EOM function here (that returns x_dot)
    # first n entries in x are qd, second n are q
    qd = x[: arm.n]
    q = x[arm.n :]

    G = arm.get_G(q, g = gravity)
    Cqd = arm.get_C(q, qd)
    M = arm.get_M(q)

    tau = np.zeros_like(q) # we assume motor torque = 0
    qdd = (np.linalg.inv(M) @  (tau - Cqd - G))

    x_dot = np.zeros_like(x)
    x_dot[:arm.n] = qdd
    x_dot[arm.n:] = qd
    
    return x_dot
    raise NotImplementedError("Complete the HW09 gravity equations of motion")


# TODO - perform numerical integration here using "solve_ivp".
# When finished, you can use the plotting code below to help you.
x0 = np.zeros(2*arm.n) 
# y0 = np.array([0,0,0,-np.pi/2,0,np.pi/4])
y0 = x0
# print("x0[0] = ", x0[0])
sol = solve_ivp(robot_grav, (t[0], t[-1]), y0, t_eval = t)


if sol is None:
    raise NotImplementedError("Complete the HW09 gravity simulation")


## NOTE: In all of the plotting code below, I assume x = [qd, q]. If you used
## x = [q, qd], you will need to change the indexing in the plotting code below.

# making an empty figure
fig = pl.figure()

# plotting the time vector "t" versus the solution vector for
# the three joint positions, entry 3-6 in sol.y
pl.plot(sol.t, sol.y[arm.n :].T)
pl.ylabel("joint positions (rad)")
pl.xlabel("time (s)")
pl.title("three-link robot falling in gravity field")
pl.show()


# now show the actual robot being simulated in pyqtgraph, this will only
# work if you have found the integration solution
# %%
# visualizing the robot acting under gravity
viz = VizScene()
viz.add_arm(arm)

for i in range(len(sol.t) - 1):
    viz.update(qs=[sol.y[arm.n :, i]])
    viz.hold(t[i + 1] - t[i])
viz.close_viz()


# %% [markdown]
# # Problem #2


# Define the dynamics function (x_dot = f(x,u)) for integration
def eom(t, x, u, qdd_des, qd_des, q_des):
    
    # TODO - calculate torque from a controller function (as in demo for one DoF)
    #      - then calculate qdd from that applied torque and other torques (C and G)
    qdd_des = qdd_des(t).flatten()
    qd_des = qd_des(t).flatten()
    q_des = q_des(t).flatten()

    qd = x[: arm.n]
    q = x[arm.n :]

    G = arm.get_G(q, g = gravity)
    Cqd = arm.get_C(q, qd)
    M = arm.get_M(q)

    
    tau = u(q, qd, q_des, qd_des, qdd_des) # we are passing in u as the controller function here, so tau is when we call it.
    qdd = (np.linalg.inv(M) @  (tau - Cqd - G))

    x_dot = np.zeros_like(x)
    x_dot[:arm.n] = qdd
    x_dot[arm.n:] = qd
    
    return x_dot
    raise NotImplementedError("Complete the HW09 controlled equations of motion")


# you can define any q_des, qd_des, and qdd_des you want, but feel free to use this
# code below if it makes sense to you. I'm just defining q as a function of time
# and then taking the symbolic derivative.
import sympy as sp

t = sp.symbols("t")
q_des_sp = sp.Matrix(
    [sp.cos(2 * sp.pi * t), sp.cos(2 * sp.pi * 2 * t), sp.cos(2 * sp.pi * 3 * t)]
)
qd_des_sp = q_des_sp.diff(t)
qdd_des_sp = qd_des_sp.diff(t)

# turn them into numpy functions so that they are faster and return
# the right data type. Now we can call these functions at any time "t"
# in the "eom" function.
q_des = sp.lambdify(t, q_des_sp, modules="numpy")
qd_des = sp.lambdify(t, qd_des_sp, modules="numpy")
qdd_des = sp.lambdify(t, qdd_des_sp, modules="numpy")

# %%
# TODO define three different control functions here and numerically integrate for each one.
# If "sol" is output from simulation, plotting can look something like this:

def PDG(q, qd, q_des, qd_des, qdd_des): # PD + gravity compensation
    Kp = 200*np.array([[2, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    Kd =  200*np.array([[1, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    tau = Kp@(q_des - q) + Kd@(qd_des - qd) + arm.get_G(q_des, g=gravity)
    return tau

def FFPD(q, qd, q_des, qd_des, qdd_des): # feed forward with PD
    Kp = 30*np.array([[1, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    Kd =  20*np.array([[1, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    tau = Kp@(q_des - q) + Kd@(qd_des - qd) \
            + arm.get_M(q_des)@qdd_des + arm.get_C(q_des, qd_des) + arm.get_G(q_des, g = gravity) + arm.B @ qd_des
    return tau


def CTC(q, qd, q_des, qd_des, qdd_des): # computed torque control with PD
    Kp = 300* np.array([[1, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    Kd =  500* np.array([[1, 0, 0],
                   [0, 1, 0],
                   [0, 0, 1]])
    tau = arm.get_M(q_des)@(qdd_des + Kp@(q_des - q) + Kd@(qd_des - qd))   \
            + arm.get_C(q_des, qd_des) + arm.get_G(q_des, g = gravity) + arm.B @ qd_des
    return tau

# u is our controller function here
# u = PDG 
# title = "PD + G control"
# u = FFPD 
# title = "PD + FeedForward"
u = CTC 
title = "PD + FeedbackLinearization/ComputedTorque"
args = (u, qdd_des, qd_des, q_des)
num_sec = 10
time = np.linspace(0, num_sec, num=100 * num_sec)
y0 = np.zeros(2*arm.n) 
sol = solve_ivp(eom, (0, num_sec), y0, method = "Radau", args = args, t_eval = time)




if num_sec is None or sol is None:
    raise NotImplementedError("Complete the HW09 controlled simulation")


pl.figure()
for i in range(arm.n):
    pl.subplot(arm.n, 1, i + 1)
    pl.plot(sol.t, sol.y[arm.n + i, :].T, label="actual")
    pl.plot(time, q_des(time)[i, :].T, "--", label="commanded")
    pl.legend()
    pl.ylabel("joint " + str(i + 1))
pl.xlabel("time (s)")
pl.suptitle(title)
pl.tight_layout()
pl.subplots_adjust(top=0.88)
pl.show()


# %% [markdown]
# # Problem #3

# If we make a "new" arm object, and call it a different variable name, we can use it
# for control, while we simulate with the original model (or vice versa). Here's a way
# to add some noise to our parameters:
percent_err = 0.10

# masses of each link with some error.
link_masses = [
    np.random.uniform(
        low=link_masses[0] * (1 - percent_err), high=link_masses[0] * (1 + percent_err)
    ),
    np.random.uniform(
        low=link_masses[1] * (1 - percent_err), high=link_masses[1] * (1 + percent_err)
    ),
    np.random.uniform(
        low=link_masses[2] * (1 - percent_err), high=link_masses[2] * (1 + percent_err)
    ),
]

# defining three different centers of mass, one for each link
r_coms = [
    np.array(
        [
            np.random.uniform(
                low=-0.1 * (1 + percent_err), high=-0.1 * (1 - percent_err)
            ),
            0,
            0,
        ]
    ),
    np.array(
        [
            np.random.uniform(
                low=-0.1 * (1 + percent_err), high=-0.1 * (1 - percent_err)
            ),
            0,
            0,
        ]
    ),
    np.array(
        [
            np.random.uniform(
                low=-0.1 * (1 + percent_err), high=-0.1 * (1 - percent_err)
            ),
            0,
            0,
        ]
    ),
]

# TODO - define a new arm model with the above parameters, and use it in your control functions below.

arm2 = dyn.SerialArmDyn(
    dh, jt=joint_type, mass=link_masses, r_com=r_coms, link_inertia=link_inertias, joint_damping=B_flat
)


#redefine eom2 to use arm2, but to call the same controllers.
def eom2(t, x, u, qdd_des, qd_des, q_des):
    
    # TODO - calculate torque from a controller function (as in demo for one DoF)
    #      - then calculate qdd from that applied torque and other torques (C and G)
    qdd_des = qdd_des(t).flatten()
    qd_des = qd_des(t).flatten()
    q_des = q_des(t).flatten()

    qd = x[: arm2.n]
    q = x[arm2.n :]

    G = arm2.get_G(q, g = gravity)
    Cqd = arm2.get_C(q, qd)
    M = arm2.get_M(q)

    
    tau = u(q, qd, q_des, qd_des, qdd_des) # we are passing in u as the controller function here, so tau is when we call it.
    qdd = (np.linalg.inv(M) @  (tau - Cqd - G))

    x_dot = np.zeros_like(x)
    x_dot[:arm2.n] = qdd
    x_dot[arm2.n:] = qd
    
    return x_dot
    raise NotImplementedError("Complete the HW09 controlled equations of motion")



# u is our controller function here
# u = PDG 
# title = "PD + G control"
# u = FFPD 
# title = "PD + FeedForward"
u = CTC 
title = "PD + FeedbackLinearization/ComputedTorque"
args = (u, qdd_des, qd_des, q_des)
num_sec = 10
time = np.linspace(0, num_sec, num=100 * num_sec)
y0 = np.zeros(2*arm2.n) 
sol = solve_ivp(eom2, (0, num_sec), y0, method = "Radau", args = args, t_eval = time)




if num_sec is None or sol is None:
    raise NotImplementedError("Complete the HW09 controlled simulation")


pl.figure()
for i in range(arm.n):
    pl.subplot(arm.n, 1, i + 1)
    pl.plot(sol.t, sol.y[arm.n + i, :].T, label="actual")
    pl.plot(time, q_des(time)[i, :].T, "--", label="commanded")
    pl.legend()
    pl.ylabel("joint " + str(i + 1))
pl.xlabel("time (s)")
pl.suptitle(title)
pl.tight_layout()
pl.subplots_adjust(top=0.88)
pl.show()
# print(np.max(np.abs(sol.y[arm.n:, :] - sol2.y[arm2.n:, :])))
# print(arm.mass, arm2.mass)
# print(arm.r_com, arm2.r_com)
# %%
