# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Parameters for the eRacing-Lab RS ULTIMATE Gen 2 motion platform.

Everything here is a best-effort transcription of eRacing-Lab's published
drawings, product pages and renders (see ``docs/RS_ULTIMATE_RESEARCH.md``).
Units are millimetres; angles are degrees.

Assembly frame (used by :mod:`tk_racing_pro.rs_model`): +X is across the
platform (left/right), +Y points toward the REAR of the cockpit (so the front
actuator pair is at negative Y), +Z is up, and the origin sits at the centre of
the aluminium bottom layer on the ground (Z = 0 is the underside of the
extrusions).

The published profile schedule ("RS COMPETITION - Aluminum Profile
requirement" drawing) is:

====  ======================  =====  =========================================
mark  profile                 qty    length / role
====  ======================  =====  =========================================
A     40120 (40 x 120)        4      1100 mm, bottom-layer corner sleds
B     40160 (40 x 160)        1       500 mm, bottom-layer centre crossmember
C     4080  (80 x 40)         2       830 mm, bottom-layer longitudinal rails
D     40160 (40 x 160)        2       930 mm, upper-layer cross beams
E     4080  (80 x 40)         2      1220 mm, upper-layer longitudinal rails
====  ======================  =====  =========================================
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MemberSpec:
    """One cut aluminium extrusion, described in the platform frame."""

    mark: str
    profile: str
    length_mm: float
    quantity: int


@dataclass(frozen=True)
class RSProfileSchedule:
    """The RS COMPETITION / RS ULTIMATE aluminium profile pack (10 cut lengths)."""

    # Bottom layer (official "Bottom Layer" drawing)
    sled_length_mm: float = 1100.0  # A, 40120
    sled_pair_gap_mm: float = 40.0  # gap between the two beams of one sled
    bottom_width_mm: float = 1100.0
    bottom_length_mm: float = 1390.0
    inner_span_mm: float = 830.0  # C length, clear span between inner A beams
    c_rail_gap_mm: float = 500.0  # clear gap between the two C rails
    b_cross_length_mm: float = 500.0  # B, 40160
    b_cross_width_mm: float = 160.0
    # Upper layer (official "Upper Layer" drawing)
    d_beam_length_mm: float = 930.0  # D, 40160
    d_beam_width_mm: float = 160.0
    d_beam_gap_mm: float = 900.0  # clear gap between the two D beams
    e_rail_length_mm: float = 1220.0  # E, 4080
    e_rail_gap_mm: float = 420.0  # clear gap between the two E rails

    @property
    def sled_depth_mm(self) -> float:
        return 2.0 * 120.0 + self.sled_pair_gap_mm  # 280 mm

    @property
    def layers(self) -> tuple[MemberSpec, ...]:
        return (
            MemberSpec("A", "40120", self.sled_length_mm, 4),
            MemberSpec("B", "40160", self.b_cross_length_mm, 1),
            MemberSpec("C", "4080", self.inner_span_mm, 2),
            MemberSpec("D", "40160", self.d_beam_length_mm, 2),
            MemberSpec("E", "4080", self.e_rail_length_mm, 2),
        )


@dataclass(frozen=True)
class RSParams:
    """Dimensions and placement of the complete RS ULTIMATE Gen 2 full kit."""

    profiles: RSProfileSchedule = field(default_factory=RSProfileSchedule)

    # --- shared extrusion thickness -------------------------------------
    member_h_mm: float = 40.0

    # --- bottom layer placement in the centred frame --------------------
    # Four A sleds: [front outer, front inner, rear inner, rear outer] by Y range
    # (computed from the schedule; see rs_model.bottom_layer_layout).

    # --- corner brackets -------------------------------------------------
    bracket_leg_mm: float = 42.0
    bracket_thickness_mm: float = 8.0
    bracket_hole_diameter_mm: float = 6.6
    brackets_modelled: int = 8  # the 8 positions drawn in the official top view
    brackets_supplied: int = 12  # drawing calls up 12; remaining 4 are spares

    # --- slick plates, slick tyres, suspension pucks ---------------------
    plate_length_x_mm: float = 530.0
    plate_depth_y_mm: float = 259.0
    plate_thickness_mm: float = 5.0
    plate_center_x_mm: float = 283.0
    plate_center_y_mm: float = 559.5
    plate_outer_radius_mm: float = 55.0
    plate_inner_radius_mm: float = 25.0
    plate_hole_diameter_mm: float = 6.6

    slick_outer_d_mm: float = 104.0  # flange
    slick_body_d_mm: float = 90.0
    slick_bore_d_mm: float = 40.0
    slick_body_h_mm: float = 30.0
    slick_flange_h_mm: float = 15.0  # total 45 mm

    puck_d_mm: float = 104.0  # suspension flange
    puck_h_mm: float = 70.0  # total height, sits on the D beam
    puck_spacing_x_mm: float = 752.0  # published rear view
    puck_spacing_y_mm: float = 1020.0  # published side view

    # --- vertical stack (Z, mm) ------------------------------------------
    z_bottom_top_mm: float = 40.0
    z_plate_top_mm: float = 45.0
    z_slick_top_mm: float = 90.0
    z_d_top_mm: float = 130.0  # "130 mm" in the official side view
    z_e_top_mm: float = 170.0
    z_puck_top_mm: float = 200.0

    # --- pivot bridge / Omni Pod -----------------------------------------
    bridge_length_x_mm: float = 460.0
    bridge_depth_y_mm: float = 140.0
    bridge_thickness_mm: float = 8.0
    bridge_bore_d_mm: float = 40.0

    # --- RS series actuators ---------------------------------------------
    actuator_size_mm: float = 80.0
    actuator_length_mm: float = 580.0  # published 80 x 80 x 580 mm, motor included
    actuator_stroke_mm: float = 150.0  # second-class RS actuators run ~100 mm
    actuator_rod_d_mm: float = 16.0
    vertical_actuator_count: int = 4
    horizontal_actuator_count: int = 3

    # --- internal actuator placement (assumed where not published) -------
    tl_axis_y_mm: float = 255.0  # TL actuators at Y = +/-255, along X
    tl_axis_z_mm: float = 82.0  # between bottom layer (40) and E rails (130)
    tl_rear_motor_at_positive_x: bool = True
    surge_axis_z_mm: float = 166.0  # above the TL actuators (Z 126..206)
    surge_rod_end_y_mm: float = -92.0
    surge_clevis_drop_mm: float = 24.0

    # --- electronics blockouts (not in the mechanical envelope) ----------
    controller_size_mm: tuple[float, float, float] = (240.0, 150.0, 62.0)
    driver_size_mm: tuple[float, float, float] = (110.0, 62.0, 160.0)  # width, depth, height
    power_unit_size_mm: tuple[float, float, float] = (215.0, 115.0, 50.0)
    driver_count: int = 7


RS = RSParams()

__all__ = ["RS", "MemberSpec", "RSParams", "RSProfileSchedule"]
