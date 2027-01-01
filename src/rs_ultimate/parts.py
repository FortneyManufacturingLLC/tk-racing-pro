# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Non-extrusion parts of the eRacing-Lab RS ULTIMATE Gen 2 (best effort).

These builders are approximate parametric reconstructions measured from the
vendor's product renders and the RS COMPETITION dimension drawings.  They are
for visualisation / reference only - not for fabrication.  Every builder
returns a ``build123d`` Part in a local frame documented in its docstring;
:mod:`rs_ultimate.model` places the parts in the assembly.

The RS-series actuators are clean-room blockouts matched to eRacing-Lab's
published 80 x 80 x 580 mm envelope and the RS ULTIMATE Gen 2 renders.  No
openly licensed full-actuator STEP for SFX-100/150 hardware was available to
vendor (GrabCAD's SFX model is SolidWorks-only and login-gated; SimFeedback
publishes STL prints only) - see docs/RS_ULTIMATE_RESEARCH.md.
"""
from __future__ import annotations

import math

from build123d import (
    Axis,
    Box,
    Circle,
    Cylinder,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    RectangleRounded,
    Rot,
    extrude,
    fillet,
    revolve,
)

from .params import RS, RSParams

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------


def _rounded_square(size: float, radius: float, height: float) -> Part:
    """Rounded-corner square prism with its base at z = 0."""
    return extrude(RectangleRounded(size, size, radius), amount=height)


def _hole_x(x: float, y: float, z: float, diameter: float, length: float) -> Part:
    return Pos(x, y, z) * Rot(0, 90, 0) * Cylinder(diameter / 2.0, length)


def _hole_y(x: float, y: float, z: float, diameter: float, length: float) -> Part:
    return Pos(x, y, z) * Rot(90, 0, 0) * Cylinder(diameter / 2.0, length)


def _bolt_circle(radius: float, count: int, phase_deg: float = 0.0):
    return [
        (
            radius * math.cos(math.radians(phase_deg + 360.0 * i / count)),
            radius * math.sin(math.radians(phase_deg + 360.0 * i / count)),
        )
        for i in range(count)
    ]


# ---------------------------------------------------------------------------
# Aluminium platform hardware
# ---------------------------------------------------------------------------


def build_corner_bracket(p: RSParams = RS) -> Part:
    """Flat triangular corner gusset, 2 bolt holes (approx.).

    Local frame: XY plane, right-angle corner at the origin, legs along +X and
    +Y, thickness along +Z from 0 to ``bracket_thickness_mm``.
    """
    leg = p.bracket_leg_mm
    thick = p.bracket_thickness_mm
    sketch = Polygon((0.0, 0.0), (leg, 0.0), (0.0, leg), align=None)
    hole_r = p.bracket_hole_diameter_mm / 2.0
    for hx, hy in ((0.60 * leg, 0.13 * leg), (0.13 * leg, 0.60 * leg)):
        sketch -= Pos(hx, hy) * Circle(hole_r)
    return extrude(sketch, amount=thick)


def build_sliding_plate(p: RSParams = RS) -> Part:
    """Grey "Slick Tire" sliding plate (4 off, rotated per corner).

    Local frame: centred in XY, thickness along +Z from 0 to
    ``plate_thickness_mm``.  The ``-X`` end is the outboard end (R55 corners);
    the ``+X`` end (R25) points inboard.
    """
    length = p.plate_length_x_mm
    depth = p.plate_depth_y_mm
    thick = p.plate_thickness_mm
    sketch = Rectangle(length, depth)
    left = sketch.vertices().sort_by(Axis.X)[:2]
    sketch = fillet(left, radius=p.plate_outer_radius_mm)
    right = sketch.vertices().sort_by(Axis.X)[-2:]
    sketch = fillet(right, radius=p.plate_inner_radius_mm)
    hole_r = p.plate_hole_diameter_mm / 2.0
    hole_positions = [
        (-185.0, depth / 2 - 16.0),
        (0.0, depth / 2 - 16.0),
        (185.0, depth / 2 - 16.0),
        (-185.0, -depth / 2 + 16.0),
        (0.0, -depth / 2 + 16.0),
        (185.0, -depth / 2 + 16.0),
        (-length / 2 + 20.0, 0.0),
        (length / 2 - 20.0, 0.0),
    ]
    for hx, hy in hole_positions:
        sketch -= Pos(hx, hy) * Circle(hole_r)
    return extrude(sketch, amount=thick)


def build_slick_tire(p: RSParams = RS) -> Part:
    """Black polymer "Slick Tire" ring with top flange, axis Z.

    Local frame: origin at the bottom centre, z = 0..45 mm.
    """
    body_r = p.slick_body_d_mm / 2.0
    flange_r = p.slick_outer_d_mm / 2.0
    bore_r = p.slick_bore_d_mm / 2.0
    body_h = p.slick_body_h_mm
    flange_h = p.slick_flange_h_mm
    total_h = body_h + flange_h

    part = Pos(0, 0, body_h / 2) * Cylinder(body_r, body_h)
    part += Pos(0, 0, body_h + flange_h / 2) * Cylinder(flange_r, flange_h)
    for zc in (body_h * 0.32, body_h * 0.66):
        groove = Pos(0, 0, zc) * Cylinder(body_r + 2.0, 3.4) - Pos(0, 0, zc) * Cylinder(
            body_r - 3.5, 3.4
        )
        part -= groove
    part -= Pos(0, 0, total_h / 2) * Cylinder(bore_r, total_h + 4.0)
    for hx, hy in _bolt_circle(flange_r - 9.0, 4, 45.0):
        part -= Pos(hx, hy, total_h / 2) * Cylinder(3.2, total_h + 4.0)
    return part


def build_suspension_puck(p: RSParams = RS) -> Part:
    """Red hard/soft suspension puck, axis Z.

    Local frame: origin at the bottom centre, z = 0..70 mm.  A revolved body
    with the damper groove around the waist and the centre socket for the
    vertical actuator rod end.
    """
    profile = [
        (0.0, 0.0),
        (p.puck_d_mm / 2.0, 0.0),
        (p.puck_d_mm / 2.0, 10.0),
        (44.0, 12.0),
        (39.0, 24.0),
        (40.5, 30.0),
        (40.5, 46.0),
        (36.0, 50.0),
        (36.0, 60.0),
        (39.0, 62.0),
        (39.0, 66.0),
        (34.0, p.puck_h_mm),
        (0.0, p.puck_h_mm),
    ]
    face = Plane.XZ * Polygon(*[(r, z) for r, z in profile], align=None)
    part = revolve(face, Axis.Z)
    part -= Pos(0, 0, p.puck_h_mm - 8.0) * Cylinder(12.0, 20.0)  # rod socket
    for hx, hy in _bolt_circle(43.0, 4, 45.0):
        part -= Pos(hx, hy, 6.0) * Cylinder(3.2, 16.0)
        part += Pos(hx, hy, 12.0) * Cylinder(5.5, 4.0)  # socket bolt head
    return part


def build_omni_pod(p: RSParams = RS) -> Part:
    """Omni Pod (a.k.a. Slick Pod) centre pivot / lateral slide, axis Z.

    Local frame: origin at the centre of the B crossmember top surface (the
    end blocks sit on the crossmember).  Overall height 90 mm; the top cap
    engages the pivot bridge bore (bridge underside is at Z = 122).
    """
    end_x = 140.0
    part = None
    for sx in (-1.0, 1.0):
        block = Pos(sx * end_x, 0, 21.0) * Box(46.0, 110.0, 42.0)
        block = fillet(block.edges().filter_by(Axis.Z), radius=6.0)
        for dx in (-12.0, 12.0):
            for dy in (-36.0, 36.0):
                block -= Pos(sx * end_x + dx, dy, 21.0) * Cylinder(3.3, 50.0)
        part = block if part is None else part + block
    for sy in (-1.0, 1.0):
        part += Pos(0, sy * 36.0, 29.0) * Rot(0, 90, 0) * Cylinder(7.0, 286.0)

    carriage = Pos(0, 0, 30.0) * Box(94.0, 98.0, 52.0)
    carriage = fillet(carriage.edges().filter_by(Axis.Z), radius=8.0)
    part += carriage
    part += Pos(0, 0, 67.5) * Cylinder(15.0, 23.0)  # pivot post z 56..79
    part += Pos(0, 0, 84.0) * Cylinder(19.0, 12.0)  # pivot cap z 78..90
    part -= Pos(0, 0, 88.0) * Cylinder(5.0, 10.0)  # pivot socket
    return part


def build_pivot_bridge(p: RSParams = RS) -> Part:
    """Black pivot bridge plate bolted under the two E rails.

    Local frame: plate centred in XY, bottom at z = 0, thickness 8 mm.  In
    the assembly it sits at Z 122..130 (pinched under the E rails); the
    Omni Pod pivot cap enters the central Ø40 bore from below.
    """
    sketch = RectangleRounded(p.bridge_length_x_mm, p.bridge_depth_y_mm, 22.0)
    sketch -= Circle(p.bridge_bore_d_mm / 2.0)
    for hx in (-216.0, 216.0):
        for hy in (-38.0, 38.0):
            sketch -= Pos(hx, hy) * Circle(4.2)
    for hx in (-120.0, 120.0):
        sketch -= Pos(hx, 0.0) * Circle(3.6)
    return extrude(sketch, amount=p.bridge_thickness_mm)


def build_surge_clevis(p: RSParams = RS) -> Part:
    """Black clevis that takes the surge actuator rod end on the rear D beam.

    Local frame: origin at the centre of the D-beam top face where the clevis
    sits; the pin axis (along X) is at local (y = 0, z = 42) = world Z 172.
    """
    part = Pos(0, 0, 4.0) * Box(90.0, 70.0, 8.0)
    for sx in (-1.0, 1.0):
        ear = Pos(sx * 16.0, 0.0, 38.5) * Box(8.0, 48.0, 63.0)  # z 7..70
        ear = fillet(ear.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], radius=10.0)
        ear -= _hole_x(sx * 16.0, 0.0, p.surge_clevis_pin_z_mm, 15.0, 20.0)
        part += ear
    part += _hole_x(0.0, 0.0, p.surge_clevis_pin_z_mm, 16.0, 58.0)
    return part


# ---------------------------------------------------------------------------
# RS-series actuators and their mounting hardware
# ---------------------------------------------------------------------------


def build_rs_actuator(end: str = "knob", p: RSParams = RS) -> Part:
    """RS-series 150 mm linear servo actuator blockout, axis +Z.

    Published envelope: 80 x 80 x 580 mm including the 80 mm flange servo
    motor.  ``end="knob"`` is the vertical actuator (black conical rod foot);
    ``end="eye"`` is the RS SOLO / COMPETITION horizontal actuator with a rod
    end eyelet.  Local frame: rod-end centre (eye or foot tip) at z = 0, motor
    top at z = 580.
    """
    size = p.actuator_size_mm  # 80
    half = size / 2.0

    # --- rod end ---------------------------------------------------------
    if end == "eye":
        part = Pos(0, 0, 0) * Rot(90, 0, 0) * Cylinder(20.0, 22.0)
        part -= Pos(0, 0, 0) * Rot(90, 0, 0) * Cylinder(9.0, 30.0)
    elif end == "knob":
        foot_profile = [
            (0.0, 0.0),
            (14.0, 0.0),
            (21.0, 5.0),
            (26.5, 16.0),
            (26.5, 24.0),
            (18.0, 24.0),
            (18.0, 30.0),
            (0.0, 30.0),
        ]
        face = Plane.XZ * Polygon(*[(r, z) for r, z in foot_profile], align=None)
        part = revolve(face, Axis.Z)
    else:
        raise ValueError(f"unknown actuator end {end!r}; choose 'knob' or 'eye'")

    # --- piston rod (z 8..100) ------------------------------------------
    part += Pos(0, 0, 54.0) * Cylinder(p.actuator_rod_d_mm / 2.0, 92.0)

    # --- front end cap (z 88..116) --------------------------------------
    part += Pos(0, 0, 88.0) * _rounded_square(size, 10.0, 28.0)

    # --- extruded aluminium body (z 116..408) ----------------------------
    body = Pos(0, 0, 116.0) * _rounded_square(size, 10.0, 292.0)
    z_mid, z_len = 262.0, 274.0
    for sign in (1.0, -1.0):
        for yc, width, depth in ((0.0, 18.0, 3.5), (27.0, 6.0, 3.0), (-27.0, 6.0, 3.0)):
            body -= Pos(sign * (half - depth / 2.0 + 1.0), yc, z_mid) * Box(
                depth + 2.0, width, z_len
            )
        for xc, width, depth in ((0.0, 18.0, 3.5), (27.0, 6.0, 3.0), (-27.0, 6.0, 3.0)):
            body -= Pos(xc, sign * (half - depth / 2.0 + 1.0), z_mid) * Box(
                width, depth + 2.0, z_len
            )
    part += body

    # --- motor mount block (z 402..470) ----------------------------------
    mount = Pos(0, 0, 402.0) * _rounded_square(size + 4.0, 9.0, 68.0)
    mount -= Pos(0, 0, 436.0) * Box(44.0, 120.0, 30.0)  # window through Y
    mount -= Pos(0, 0, 436.0) * Box(120.0, 44.0, 30.0)  # window through X
    part += mount

    # --- 80 mm flange servo motor (z 470..554) + fins + round cap --------
    motor = Pos(0, 0, 470.0) * _rounded_square(size - 4.0, 10.0, 82.0)
    for i in range(6):
        motor += Pos(0, 0, 476.0 + i * 8.5) * _rounded_square(size, 10.0, 3.6)
    motor += Pos(0, 0, 565.0) * Cylinder(37.0, 30.0)  # z 550..580
    part += motor
    return part


def build_tl_clevis(p: RSParams = RS) -> Part:
    """Black rod-end clevis bracket for a traction-loss actuator.

    Local frame: origin on the E-rail inner face at actuator axis height;
    +X points into the gap, +Y along the rail, +Z up.  Pin centre at
    local (42, 0, 0).
    """
    part = Pos(5.0, 0, 0) * Box(10.0, 86.0, 76.0)
    for sy in (-1.0, 1.0):
        ear = Pos(32.0, sy * 26.0, 0) * Box(46.0, 10.0, 46.0)
        ear = fillet(ear.edges().filter_by(Axis.Y).group_by(Axis.X)[-1], radius=10.0)
        ear -= _hole_y(42.0, sy * 26.0, 0.0, 15.0, 14.0)
        part += ear
    part += _hole_y(42.0, 0.0, 0.0, 16.0, 76.0)
    return part


def build_tl_saddle(p: RSParams = RS) -> Part:
    """Black cradle that carries a TL actuator's motor mount on the C rail.

    Local frame: origin at the centre of the C-rail top face below the motor
    mount block; +Z up from the rail top.  Two cheek plates hug the mount
    block (1 mm clearance) with a cross pin; the block itself rests on the
    rail top.
    """
    part = None
    for sy in (-1.0, 1.0):
        cheek = Pos(0, sy * 48.0, 39.0) * Box(100.0, 10.0, 78.0)
        cheek = fillet(cheek.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], radius=16.0)
        cheek -= _hole_y(0.0, sy * 48.0, 44.0, 11.0, 16.0)
        part = cheek if part is None else part + cheek
    part += _hole_y(0.0, 0.0, 44.0, 12.0, 104.0)
    return part


def build_surge_riser(p: RSParams = RS) -> Part:
    """Black motor-end riser for the surge actuator on the B crossmember.

    Local frame: origin at the centre of the B-crossmember top face where the
    riser sits (assembly Z = 40); the trunnion pivot axis (along X) is at
    local (y = -8, z = 132) = world Z 172.  The web rises to the underside of
    the surge mount block and two cheeks hug its sides.
    """
    part = Pos(0, -18.0, 5.0) * Box(100.0, 24.0, 10.0)  # base on the B crossmember
    part += Pos(0, -14.0, 50.0) * Box(100.0, 14.0, 80.0)  # web z 10..90
    for sx in (-1.0, 1.0):
        cheek = Pos(sx * 50.0, -16.0, 105.0) * Box(8.0, 24.0, 70.0)  # z 70..140
        cheek = fillet(cheek.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], radius=8.0)
        cheek -= _hole_x(sx * 50.0, -8.0, 132.0, 15.0, 16.0)
        part += cheek
    part += _hole_x(0.0, -8.0, 132.0, 16.0, 116.0)
    return part


# ---------------------------------------------------------------------------
# Electronics blockouts (included in the kit, modelled as simple boxes)
# ---------------------------------------------------------------------------


def build_amc_controller(p: RSParams = RS) -> Part:
    """Thanos AMC 7-channel motion controller blockout.

    Local frame: origin at the bottom centre; X width, Y depth, +Z up (top
    face carries the 7 D-sub connectors, LCD, knob and keys).
    """
    width, depth, height = p.controller_size_mm
    part = Pos(0, 0, height / 2.0) * Box(width, depth, height)
    part = fillet(part.edges().filter_by(Axis.Z), radius=5.0)
    top = height
    for i in range(7):
        cx = (i - 3) * 31.0
        part += Pos(cx, depth / 2.0 - 26.0, top + 2.5) * Box(27.0, 12.0, 6.0)
        part += Pos(cx, depth / 2.0 - 22.5, top + 4.0) * Box(19.0, 6.0, 6.0)
    part -= Pos(-52.0, -18.0, top - 0.5) * Box(68.0, 24.0, 2.0)  # LCD window
    part += Pos(52.0, -14.0, top + 7.5) * Cylinder(11.0, 16.0)  # rotary encoder
    for dx, dy in ((30.0, 2.0), (44.0, 10.0), (44.0, -6.0), (58.0, 2.0)):
        part += Pos(dx, dy, top + 1.0) * Cylinder(4.0, 3.0)
    part += (
        Pos(width / 2.0 + 2.0, 24.0, height / 2.0) * Rot(0, 90, 0) * Cylinder(8.0, 8.0)
    )  # E-stop / power connector
    return part


def build_servo_driver(p: RSParams = RS) -> Part:
    """AASD-15A-class AC servo driver blockout (7 off).

    Local frame: origin at the bottom centre; X width 110, Y depth 62, +Z up
    160 mm; front panel faces +Y, heatsink fins on -Y.
    """
    width, depth, height = p.driver_size_mm
    part = Pos(0, 0, height / 2.0) * Box(width, depth, height)
    part += Pos(0, -depth / 2.0 - 3.0, height / 2.0) * Box(width - 14.0, 6.0, height - 16.0)
    for i in range(9):
        fx = -44.0 + i * 11.0
        part += Pos(fx, -depth / 2.0 - 13.0, height / 2.0) * Box(4.0, 14.0, height - 22.0)
    front = depth / 2.0
    part += Pos(-18.0, front + 1.5, height - 42.0) * Box(46.0, 3.0, 26.0)  # display bezel
    part -= Pos(-18.0, front + 3.2, height - 42.0) * Box(36.0, 2.0, 16.0)
    for i in range(4):
        part += Pos(18.0 + i * 12.0, front + 2.0, height - 64.0) * Cylinder(4.0, 4.0)
    part += Pos(0, front + 4.0, 26.0) * Box(width - 24.0, 8.0, 22.0)  # terminal cover
    return part


def build_power_unit(p: RSParams = RS) -> Part:
    """Power supply unit blockout, origin at the bottom centre, +Z up."""
    width, depth, height = p.power_unit_size_mm
    part = Pos(0, 0, height / 2.0) * Box(width, depth, height)
    part = fillet(part.edges().filter_by(Axis.Z), radius=3.0)
    part -= Pos(-width * 0.2, 0.0, height - 0.6) * Cylinder(36.0, 2.2)  # fan recess
    part += Pos(-width * 0.2, 0.0, height - 0.45) * Cylinder(12.0, 4.1)
    for i in range(6):
        part += Pos(width / 2.0 - 22.0, -30.0 + i * 12.0, height + 3.5) * Box(24.0, 6.0, 9.0)
    for i in range(8):
        part -= Pos(-width / 2.0 + 30.0 + i * 20.0, depth / 2.0 - 1.0, height / 2.0) * Box(
            8.0, 4.0, height * 0.5
        )
    return part


__all__ = [
    "build_amc_controller",
    "build_corner_bracket",
    "build_omni_pod",
    "build_pivot_bridge",
    "build_power_unit",
    "build_rs_actuator",
    "build_servo_driver",
    "build_slick_tire",
    "build_sliding_plate",
    "build_surge_clevis",
    "build_surge_riser",
    "build_suspension_puck",
    "build_tl_clevis",
    "build_tl_saddle",
]
