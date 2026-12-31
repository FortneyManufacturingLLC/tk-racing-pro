# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Aluminium plate parts for the TK Racing Pro.

Three unique plates make up the rig:

* :func:`build_mount_plate` - 118.9 x 154.3 x 6.35 mm rounded plate, 6 x Ø6.35
  holes (2 off: one horizontal in the wheel deck, one vertical on the left rail)
* :func:`build_side_plate` - 10 mm side plate, 360 x 160 mm envelope with the
  rounded underside lobe, 60° heel, slots and Ø10 holes (2 off, identical)
* :func:`build_top_plate` - 10 mm wheel-deck top plate, 600 x 360 mm with 12
  slots and 4 x Ø8 corner holes (1 off)

Each builder returns a Part in local coordinates: the plate's 2-D outline lies
in XY with its bounding box starting at the origin, thickness extruded along +Z
from 0 to ``thickness_mm``.  :mod:`tk_racing_pro.model` locates the parts in the rig.
"""
from __future__ import annotations

import math

from build123d import (
    Align,
    BuildPart,
    BuildSketch,
    Circle,
    Edge,
    Face,
    Locations,
    Mode,
    Part,
    Rectangle,
    RectangleRounded,
    SlotCenterToCenter,
    Wire,
    extrude,
    insert,
)

from .params import (
    MOUNT_PLATE,
    SIDE_PLATE,
    TOP_PLATE,
    MountPlateParams,
    SidePlateParams,
    SlotParams,
    TopPlateParams,
)


def _slot_into_sketch(slot: SlotParams) -> None:
    """Subtract one obround slot at its absolute centre in the active sketch."""
    with Locations(slot.center_mm):
        SlotCenterToCenter(
            slot.span_mm,
            slot.width_mm,
            rotation=0.0 if slot.axis == "x" else 90.0,
            mode=Mode.SUBTRACT,
        )


def build_mount_plate(params: MountPlateParams = MOUNT_PLATE) -> Part:
    """Build the 6.35 mm mounting plate (local XY = plate face, +Z = thickness)."""
    with BuildPart() as part:
        with BuildSketch():
            RectangleRounded(
                params.width_mm,
                params.height_mm,
                params.corner_radius_mm,
                align=(Align.MIN, Align.MIN),
            )
            with Locations(*params.hole_positions_mm):
                Circle(params.hole_diameter_mm / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=params.thickness_mm)
    return part.part


def _side_plate_outer_face(params: SidePlateParams) -> Face:
    """Outline of the side plate in local (U, V) = (length, height) coordinates."""
    length = params.length_mm
    height = params.height_mm
    shoulder = params.shoulder_height_mm

    # --- rounded lobe under the shoulder: tangent from (0, shoulder) to the
    # notch circle, arc under it, then the 65-degree tangent back up to the shoulder
    c1u, c1v = params.notch_center_mm
    r1 = params.notch_radius_mm
    du, dv = -c1u, shoulder - c1v
    dist = math.hypot(du, dv)
    a_to_p = math.atan2(dv, du)
    a_t1 = a_to_p + math.acos(r1 / dist)
    exit_deg = params.notch_exit_angle_deg
    a_t2 = math.radians(exit_deg - 90.0)
    t1 = (c1u + r1 * math.cos(a_t1), c1v + r1 * math.sin(a_t1))
    t2 = (c1u + r1 * math.cos(a_t2), c1v + r1 * math.sin(a_t2))
    a_mid = (a_t1 + a_t2) / 2.0
    # make the midpoint lie on the short (lower) CCW arc from T1 to T2
    if a_t2 < a_t1:
        a_mid = (a_t1 + a_t2 + 2.0 * math.pi) / 2.0
    notch_mid = (c1u + r1 * math.cos(a_mid), c1v + r1 * math.sin(a_mid))
    exit_len = (shoulder - t2[1]) / math.sin(math.radians(exit_deg))
    p_exit = (
        t2[0] + exit_len * math.cos(math.radians(exit_deg)),
        t2[1] + exit_len * math.sin(math.radians(exit_deg)),
    )

    # --- rear heel: diagonal at heel_line_angle descending to the radiused heel
    r2 = params.heel_corner_radius_mm
    c2 = (length - r2, r2)
    heel_deg = params.heel_line_angle_deg
    a_t4 = math.radians(270.0 - heel_deg)
    t4 = (c2[0] + r2 * math.cos(a_t4), c2[1] + r2 * math.sin(a_t4))
    heel_run = (shoulder - t4[1]) / math.sin(math.radians(heel_deg))
    p_line_end = (t4[0] - heel_run * math.cos(math.radians(heel_deg)), shoulder)
    heel_mid_ang = math.radians((270.0 - heel_deg + 360.0) / 2.0)
    heel_mid = (
        c2[0] + r2 * math.cos(heel_mid_ang),
        c2[1] + r2 * math.sin(heel_mid_ang),
    )

    def pt(xy: tuple[float, float]):
        return (xy[0], xy[1], 0.0)

    edges = [
        Edge.make_three_point_arc(pt(t4), pt(heel_mid), pt((length, r2))),
        Edge.make_line(pt((length, r2)), pt((length, height))),
        Edge.make_line(pt((length, height)), pt((0.0, height))),
        Edge.make_line(pt((0.0, height)), pt((0.0, shoulder))),
        Edge.make_line(pt((0.0, shoulder)), pt(t1)),
        Edge.make_three_point_arc(pt(t1), pt(notch_mid), pt(t2)),
        Edge.make_line(pt(t2), pt(p_exit)),
        Edge.make_line(pt(p_exit), pt(p_line_end)),
        Edge.make_line(pt(p_line_end), pt(t4)),
    ]
    return Face(Wire(edges))


def build_side_plate(params: SidePlateParams = SIDE_PLATE) -> Part:
    """Build the 10 mm wheel-deck side plate (local XY = face, +Z = thickness)."""
    outer = _side_plate_outer_face(params)
    with BuildPart() as part:
        with BuildSketch():
            insert(outer)
            for slot in params.slots:
                _slot_into_sketch(slot)
            with Locations(*params.hole_positions_mm):
                Circle(params.hole_diameter_mm / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=params.thickness_mm)
    return part.part


def build_top_plate(params: TopPlateParams = TOP_PLATE) -> Part:
    """Build the 10 mm wheel-deck top plate (local XY = face, +Z = thickness)."""
    with BuildPart() as part:
        with BuildSketch():
            Rectangle(
                params.length_mm,
                params.depth_mm,
                align=(Align.MIN, Align.MIN),
            )
            for slot in params.slots:
                _slot_into_sketch(slot)
            with Locations(*params.corner_hole_positions_mm):
                Circle(params.corner_hole_diameter_mm / 2.0, mode=Mode.SUBTRACT)
        extrude(amount=params.thickness_mm)
    return part.part


__all__ = ["build_mount_plate", "build_side_plate", "build_top_plate"]
