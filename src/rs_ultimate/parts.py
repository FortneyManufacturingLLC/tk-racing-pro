# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Non-extrusion parts of the eRacing-Lab RS ULTIMATE Gen 2 (best effort).

These builders are approximate parametric reconstructions measured from the
vendor's product renders and the RS COMPETITION dimension drawings.  They are
for visualisation / reference only - not for fabrication.  Every builder
returns a ``build123d`` Part in a local frame documented in its docstring;
:mod:`rs_ultimate.model` places the parts in the assembly.

The RS-series actuators are clean-room blockouts matched to eRacing-Lab's
published 80 x 80 x 580 mm envelope and the RS ULTIMATE Gen 2 renders.  All
seven actuators in the kit are the same unit (cylinder assembly + piston rod
with conical foot); only the rod-end mounting differs (vertical actuators seat
the foot in the suspension pucks, horizontal actuators capture it in wide
forks).  No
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
    Cone,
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
    part -= Pos(0, 0, p.puck_h_mm - 8.0) * Cylinder(12.0, 20.0)  # rod shaft socket
    # wide conical seat: the rod foot rotates with its vertical actuator (up to ~12.5 deg at
    # the narrowest spacing) about the puck top without digging into the puck rim
    part -= Pos(0, 0, p.puck_h_mm - 5.0) * Cone(bottom_radius=12.0, top_radius=22.0, height=10.0)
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
    """Black clevis that captures the surge actuator's conical foot on the front D beam.

    The RS actuators are identical, so the horizontal ones keep their conical
    foot; the clevis is a wide fork (72 mm clear gap, enough for the foot to
    swing with the actuator as the upper layer moves) that captures the Ø53
    foot between the cheeks.  Local frame: origin at the centre of the D-beam
    top face where the clevis sits; the pin axis (along X) is at local
    (y = 0, z = ``surge_clevis_pin_z_mm``) = world Z ``surge_axis_z_mm`` (174),
    the neutral foot-tip position.
    """
    part = Pos(0, 0, 4.0) * Box(90.0, 70.0, 8.0)
    for sx in (-1.0, 1.0):
        ear = Pos(sx * 40.0, 0.0, 38.5) * Box(8.0, 48.0, 63.0)  # x 36..44, z 7..70
        ear = fillet(ear.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], radius=10.0)
        ear -= _hole_x(sx * 40.0, 0.0, p.surge_clevis_pin_z_mm, 32.0, 20.0)
        part += ear
    return part


# ---------------------------------------------------------------------------
# RS-series actuators and their mounting hardware
# ---------------------------------------------------------------------------


def build_rs_actuator_rod(p: RSParams = RS) -> Part:
    """RS-series actuator piston rod with its conical foot (the moving piece), axis +Z.

    All seven actuators in the RS ULTIMATE kit are the same RS-series unit: the
    same cylinder/motor assembly and the same piston rod with the black conical
    rubber foot.  The vertical actuators stand on that foot in the red suspension
    pucks; the horizontal actuators have the same foot captured in their clevises
    (see the vendored RS SOLO / RS COMPETITION renders).

    Local frame: foot tip at z = 0; foot z = 0..30 mm, Ø16 rod z = 8..215 mm.
    The upper rod (to ``actuator_rod_top_z_mm`` = 215 mm) stays hidden inside the
    cylinder assembly through the whole ±75 mm stroke (it telescopes in the viewer).
    """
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
    rod_top = p.actuator_rod_top_z_mm
    part += Pos(0, 0, (8.0 + rod_top) / 2.0) * Cylinder(
        p.actuator_rod_d_mm / 2.0, rod_top - 8.0
    )
    return part


def build_rs_actuator_body(p: RSParams = RS) -> Part:
    """RS-series actuator cylinder assembly (the piece the rod slides into), axis +Z.

    Front end cap, grooved 80 x 80 mm extruded body, motor-mount block (with the
    trunnion centre at ``actuator_trunnion_z_mm`` = 450 mm), 80 mm flange servo
    motor and rear cap.  Local frame: rod-end centre at z = 0, body spans
    z = 118..580 mm (so at the neutral mid-stroke position the rod is exposed
    between the rod end and the front cap and can extend/retract ±75 mm).
    """
    size = p.actuator_size_mm  # 80
    half = size / 2.0
    cap_bottom = p.actuator_front_cap_z_mm  # 118
    cap_height = 28.0

    # --- front end cap (z 118..146) --------------------------------------
    part = Pos(0, 0, cap_bottom) * _rounded_square(size, 10.0, cap_height)

    # --- extruded aluminium body (z 145..416, 1 mm overlap into the cap) --
    body_top = 416.0
    body = Pos(0, 0, cap_bottom + cap_height - 1.0) * _rounded_square(
        size, 10.0, body_top - (cap_bottom + cap_height - 1.0)
    )
    z_mid, z_len = 281.0, 256.0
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

    # --- motor mount block (z 415..484; trunnion centre at 450) ------------
    trunnion = p.actuator_trunnion_z_mm
    mount_bottom = body_top - 1.0
    mount_height = trunnion + 34.0 - mount_bottom  # 68 mm, symmetric about the trunnion
    mount = Pos(0, 0, mount_bottom) * _rounded_square(size + 4.0, 9.0, mount_height)
    mount -= Pos(0, 0, trunnion) * Box(44.0, 120.0, 30.0)  # window through Y
    mount -= Pos(0, 0, trunnion) * Box(120.0, 44.0, 30.0)  # window through X
    part += mount

    # --- 80 mm flange servo motor (z 483..566) + fins + round cap (to 580) --
    motor = Pos(0, 0, mount_bottom + mount_height - 1.0) * _rounded_square(size - 4.0, 10.0, 83.0)
    for i in range(6):
        motor += Pos(0, 0, 490.0 + i * 8.5) * _rounded_square(size, 10.0, 3.6)
    motor += Pos(0, 0, 563.0) * Cylinder(37.0, 34.0)  # z 546..580
    part += motor
    return part


def build_rs_actuator(p: RSParams = RS) -> Part:
    """Combined (legacy single-piece) RS-series actuator: rod unioned with its body."""
    return build_rs_actuator_body(p) + build_rs_actuator_rod(p)


def build_tl_clevis(p: RSParams = RS) -> Part:
    """Black clevis bracket that captures a traction-loss actuator's conical foot.

    The RS actuators are identical, so the TL actuators keep their conical foot;
    the clevis is a wide fork (72 mm clear gap, enough for the foot to swing
    with the actuator under sway/surge/yaw) that captures the Ø53 foot between
    the cheeks.  Local frame: origin on the E-rail inner face at actuator axis
    height; +X points into the gap, +Y along the rail, +Z up.  Pin centre
    (neutral foot tip) at local (42, 0, 0).
    """
    part = Pos(5.0, 0, 0) * Box(10.0, 112.0, 76.0)  # y -56..56 carries the wider cheeks
    for sy in (-1.0, 1.0):
        # ears run from local x 2 to 72 so they flank the whole conical foot
        ear = Pos(37.0, sy * 41.0, 0) * Box(70.0, 10.0, 46.0)  # y 36..46 / -46..-36
        ear = fillet(ear.edges().filter_by(Axis.Y).group_by(Axis.X)[-1], radius=10.0)
        ear -= _hole_y(42.0, sy * 41.0, 0.0, 32.0, 14.0)
        part += ear
    return part


def build_tl_saddle(p: RSParams = RS) -> Part:
    """Black cradle that carries a TL actuator's motor mount on the C rail.

    Local frame: origin at the centre of the C-rail top face below the motor
    mount block; +Z up from the rail top.  Two cheek plates flank the mount
    block with 8 mm clearance per side (the 84 x 68 mm block tilts up to about
    11 deg in plan as the rod end swings, reaching ~48 mm half-width around the
    trunnion) with a cross pin through its window; the block rests on the rail top.
    """
    part = None
    for sy in (-1.0, 1.0):
        cheek = Pos(0, sy * 55.0, 39.0) * Box(100.0, 10.0, 78.0)  # y 50..60 / -60..-50
        cheek = fillet(cheek.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], radius=16.0)
        cheek -= _hole_y(0.0, sy * 55.0, 44.0, 11.0, 16.0)
        part = cheek if part is None else part + cheek
    part += _hole_y(0.0, 0.0, 44.0, 12.0, 128.0)
    return part


def build_surge_riser(p: RSParams = RS) -> Part:
    """Black motor-end riser for the surge actuator on the B crossmember.

    Local frame: origin at the centre of the B-crossmember top face where the
    riser sits (assembly Z = 40); the trunnion pivot axis (along X) is at
    local (y = -8, z = ``surge_axis_z_mm`` - 40 = 134) = world Z 174.  The web
    rises to just under the surge mount block (2 mm below its underside) and
    two cheeks flank the block, whose corners stay clear of the cheeks as the
    actuator swings in plan.
    """
    pivot_z = p.surge_axis_z_mm - p.z_bottom_top_mm  # 134
    part = Pos(0, -18.0, 5.0) * Box(124.0, 24.0, 10.0)  # base on the B crossmember, x -62..62
    part += Pos(0, -14.0, 50.0) * Box(124.0, 14.0, 80.0)  # web x -62..62, z 10..90 (world 50..130)
    for sx in (-1.0, 1.0):
        # inner faces at x = +/-52: the 84 mm mount block swings up to ~13 deg in plan around
        # the pivot (corners reach ~48 mm half-width), so the cheeks keep clear of it
        cheek = Pos(sx * 56.0, -16.0, 106.0) * Box(8.0, 24.0, 80.0)  # x 52..60, z 66..146
        cheek = fillet(cheek.edges().filter_by(Axis.X).group_by(Axis.Z)[-1], radius=8.0)
        cheek -= _hole_x(sx * 56.0, -8.0, pivot_z, 15.0, 16.0)
        part += cheek
    part += _hole_x(0.0, -8.0, pivot_z, 16.0, 124.0)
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
    "build_rs_actuator_body",
    "build_rs_actuator_rod",
    "build_servo_driver",
    "build_slick_tire",
    "build_sliding_plate",
    "build_surge_clevis",
    "build_surge_riser",
    "build_suspension_puck",
    "build_tl_clevis",
    "build_tl_saddle",
]
