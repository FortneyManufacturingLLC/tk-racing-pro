# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Parameters for the eRacing-Lab RS ULTIMATE Gen 2 motion platform.

Everything here is a best-effort transcription of eRacing-Lab's published
drawings, product pages and renders (see ``docs/RS_ULTIMATE_RESEARCH.md``).
Units are millimetres; angles are degrees.

Assembly frame (used by :mod:`rs_ultimate.model`): +X is across the platform
(left/right), +Y points toward the REAR of the cockpit (the front actuator pair
is at negative Y), +Z is up, and the origin sits at the centre of the aluminium
bottom layer on the ground (Z = 0 is the underside of the extrusions).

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

Chassis adaptation
------------------
The four vertical actuators (and the suspension pucks / slick rings beneath
them) sit on the upper-layer D beams.  eRacing-Lab requires the left-right
actuator spacing to be 660-830 mm and the front-rear spacing to be
1020-1100 mm, so that the kit can be clamped to different 40-series cockpits.
:class:`RSParams` exposes those two spacings as ``actuator_spacing_x_mm`` and
``actuator_spacing_y_mm``; :meth:`RSParams.spacing_limits_mm` reports the range
this reference geometry can actually realise without parts colliding, and
:mod:`rs_ultimate.chassis` holds the per-cockpit presets and fit checks.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field

# eRacing-Lab's published actuator spacing requirement for the RS COMPETITION
# platform (product page "Requirement" section).
ERACING_SPACING_X_RANGE_MM: tuple[float, float] = (660.0, 830.0)  # left-right
ERACING_SPACING_Y_RANGE_MM: tuple[float, float] = (1020.0, 1100.0)  # front-rear

#: Optional 40 mm universal actuator spacers (eRacing-Lab offers 0-4 of them).
SPACER_STEP_MM = 40.0
SPACER_MAX_COUNT = 4


@dataclass(frozen=True)
class MemberSpec:
    """One cut aluminium extrusion, described in the platform frame."""

    mark: str
    profile: str
    length_mm: float
    quantity: int


@dataclass(frozen=True)
class RSProfileSchedule:
    """The RS COMPETITION / RS ULTIMATE aluminium profile pack (11 cut pieces)."""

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
    def e_rail_outer_x_mm(self) -> float:
        """|X| of the outer faces of the two E rails (290 mm)."""
        return self.e_rail_gap_mm / 2.0 + 80.0

    @property
    def d_beam_centre_y_mm(self) -> float:
        """|Y| of the D-beam centrelines (530 mm)."""
        return self.d_beam_gap_mm / 2.0 + self.d_beam_width_mm / 2.0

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

    # --- corner brackets -------------------------------------------------
    bracket_leg_mm: float = 42.0
    bracket_thickness_mm: float = 8.0
    bracket_hole_diameter_mm: float = 6.6
    brackets_modelled: int = 8  # the 8 positions drawn in the official top view
    brackets_supplied: int = 12  # drawing calls up 12; the remaining 4 are spares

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

    # --- chassis-adaptable vertical actuator positions -------------------
    # X/Y spacing of the four vertical actuators (and of the suspension pucks
    # and slick rings directly beneath them).  Defaults = published 752 x 1020.
    actuator_spacing_x_mm: float = 752.0
    actuator_spacing_y_mm: float = 1020.0

    # --- vertical stack (Z, mm) ------------------------------------------
    z_bottom_top_mm: float = 40.0
    z_plate_top_mm: float = 45.0
    z_slick_top_mm: float = 90.0
    z_d_top_mm: float = 130.0  # "130 mm" in the official side view
    z_e_top_mm: float = 170.0
    z_puck_top_mm: float = 200.0
    # Mounted cockpit base-frame underside (RS Z): the base frame is clamped along the
    # vertical actuator bodies instead of resting just above the platform.  At 300 mm it
    # overlaps the actuator front cap/body (RS 318..780) and the rigid frame keeps at least
    # ~25 mm clearance to the pucks (top RS 200) and E rails through the whole heave /
    # pitch / roll envelope (heave -75 lowers the underside to 225 mm before tilt; checked
    # with the actual 40120 frame and the 6-DOF kinematics over the spacing range).
    z_mounted_base_mm: float = 300.0

    # --- pivot bridge / Omni Pod -----------------------------------------
    bridge_length_x_mm: float = 460.0
    bridge_depth_y_mm: float = 120.0
    bridge_thickness_mm: float = 8.0
    bridge_bore_d_mm: float = 40.0

    # --- RS series actuators ---------------------------------------------
    actuator_size_mm: float = 80.0
    actuator_mount_size_mm: float = 84.0  # motor-mount block outside size
    actuator_length_mm: float = 580.0  # published 80 x 80 x 580 mm, motor included
    actuator_stroke_mm: float = 150.0  # auxiliary RS actuators run ~100 mm
    auxiliary_stroke_mm: float = 100.0
    actuator_rod_d_mm: float = 16.0
    # Two-piece actuator layout (rod-end centre at local z = 0, motor top at 580 m):
    # the cylinder assembly starts at the front cap and the piston rod runs up to
    # actuator_rod_top_z_mm, staying hidden inside the body through the stroke.
    actuator_front_cap_z_mm: float = 118.0
    actuator_trunnion_z_mm: float = 450.0  # motor-mount block centre (pivot axis)
    actuator_rod_top_z_mm: float = 215.0
    vertical_actuator_count: int = 4
    horizontal_actuator_count: int = 3

    # --- internal actuator placement (assumed where not published) -------
    tl_axis_y_mm: float = 255.0  # TL actuators at Y = +/-255, along X
    tl_axis_z_mm: float = 82.0  # between bottom layer (40) and E rails (130)
    surge_axis_z_mm: float = 174.0  # clears the D beams / pivot bridge (top 130): body 4 mm, mount block 2 mm
    surge_rod_end_y_mm: float = -520.0  # rod-end clevis on the front D beam
    surge_clevis_pin_z_mm: float = 44.0  # pin height above the D-beam top (130 + 44 = 174)

    # --- electronics blockouts (not in the mechanical envelope) ----------
    controller_size_mm: tuple[float, float, float] = (240.0, 150.0, 62.0)
    driver_size_mm: tuple[float, float, float] = (110.0, 62.0, 160.0)  # width, depth, height
    power_unit_size_mm: tuple[float, float, float] = (215.0, 115.0, 50.0)
    driver_count: int = 7

    # ------------------------------------------------------------------
    # Derived geometry helpers
    # ------------------------------------------------------------------
    @property
    def slick_radius_mm(self) -> float:
        """Radius of the largest round part that travels with the actuator (52 mm)."""
        return max(self.slick_outer_d_mm, self.puck_d_mm) / 2.0

    @property
    def actuator_xy_mm(self) -> tuple[tuple[float, float], ...]:
        """The four vertical-actuator / puck / slick-ring centres (FL, FR, RR, RL)."""
        hx = self.actuator_spacing_x_mm / 2.0
        hy = self.actuator_spacing_y_mm / 2.0
        return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]

    def spacing_limits_mm(self) -> dict[str, tuple[float, float]]:
        """Ranges of actuator spacing this reference geometry can realise.

        ==============  =================  ==================  ==============
        key             model geometry     eRacing-Lab spec    effective
        ==============  =================  ==================  ==============
        ``x`` (L-R)     684 .. 826         660 .. 830          684 .. 826
        ``y`` (F-R)     1004 .. 1116       1020 .. 1100        1020 .. 1100
        ==============  =================  ==================  ==============

        Model limits come from keeping the Ø104 suspension puck / slick ring on
        the D beam and clear of the E rails in X, and on the D beam in Y; the
        sliding plates under the rings are checked as well.  The effective
        range is the intersection with eRacing-Lab's published requirement.
        """
        sch = self.profiles
        r = self.slick_radius_mm
        x_lo_model = 2.0 * (sch.e_rail_outer_x_mm + r)  # clear the E rails
        x_hi_model = sch.d_beam_length_mm - 2.0 * r  # stay on the D beams
        d0 = sch.d_beam_centre_y_mm - sch.d_beam_width_mm / 2.0
        d1 = sch.d_beam_centre_y_mm + sch.d_beam_width_mm / 2.0
        y_lo_model = 2.0 * (d0 + r)
        y_hi_model = 2.0 * (d1 - r)
        # slick ring must also rest fully on its sliding plate
        px = self.plate_center_x_mm + self.plate_length_x_mm / 2.0 - r
        py_hi = self.plate_center_y_mm + self.plate_depth_y_mm / 2.0 - r
        py_lo = self.plate_center_y_mm - self.plate_depth_y_mm / 2.0 + r
        x_hi_model = min(x_hi_model, 2.0 * px)
        y_lo_model = max(y_lo_model, 2.0 * py_lo)
        y_hi_model = min(y_hi_model, 2.0 * py_hi)
        return {
            "x_model": (round(x_lo_model, 3), round(x_hi_model, 3)),
            "y_model": (round(y_lo_model, 3), round(y_hi_model, 3)),
            "x_spec": ERACING_SPACING_X_RANGE_MM,
            "y_spec": ERACING_SPACING_Y_RANGE_MM,
            "x_effective": (
                max(x_lo_model, ERACING_SPACING_X_RANGE_MM[0]),
                min(x_hi_model, ERACING_SPACING_X_RANGE_MM[1]),
            ),
            "y_effective": (
                max(y_lo_model, ERACING_SPACING_Y_RANGE_MM[0]),
                min(y_hi_model, ERACING_SPACING_Y_RANGE_MM[1]),
            ),
        }

    def validate(self) -> RSParams:
        """Raise ``ValueError`` if a parameter set cannot be built cleanly."""
        lim = self.spacing_limits_mm()
        x = self.actuator_spacing_x_mm
        y = self.actuator_spacing_y_mm
        lo, hi = lim["x_spec"]
        if not (lo <= x <= hi):
            raise ValueError(
                f"actuator_spacing_x_mm={x:g} is outside eRacing-Lab's 660-830 mm range"
            )
        lo, hi = lim["x_effective"]
        if not (lo - 1e-9 <= x <= hi + 1e-9):
            raise ValueError(
                f"actuator_spacing_x_mm={x:g} is outside this reference geometry's "
                f"realisable range {lo:g}-{hi:g} mm (puck / slick ring would leave "
                "the D beams or hit the E rails); adjust the platform or use 684-826 mm"
            )
        lo, hi = lim["y_spec"]
        if not (lo <= y <= hi):
            raise ValueError(
                f"actuator_spacing_y_mm={y:g} is outside eRacing-Lab's 1020-1100 mm range"
            )
        lo, hi = lim["y_effective"]
        if not (lo - 1e-9 <= y <= hi + 1e-9):
            raise ValueError(
                f"actuator_spacing_y_mm={y:g} is outside this reference geometry's "
                f"realisable range {lo:g}-{hi:g} mm"
            )
        zs = (
            self.z_bottom_top_mm,
            self.z_plate_top_mm,
            self.z_slick_top_mm,
            self.z_d_top_mm,
            self.z_e_top_mm,
            self.z_puck_top_mm,
        )
        if any(b <= a for a, b in itertools.pairwise(zs)):
            raise ValueError(f"vertical stack heights must be strictly increasing, got {zs}")
        return self

    def with_spacing(self, x_mm: float, y_mm: float) -> RSParams:
        """Return a copy with new vertical-actuator spacing, validated."""
        from dataclasses import replace

        return replace(self, actuator_spacing_x_mm=float(x_mm), actuator_spacing_y_mm=float(y_mm)).validate()

    def suggested_spacer_count(self, gap_mm: float) -> int:
        """Number of 40 mm spacers that best fill a horizontal gap (0-4)."""
        if gap_mm <= 0.0:
            return 0
        return max(0, min(SPACER_MAX_COUNT, math.floor((gap_mm + 1e-9) / SPACER_STEP_MM)))


RS = RSParams()

__all__ = [
    "ERACING_SPACING_X_RANGE_MM",
    "ERACING_SPACING_Y_RANGE_MM",
    "RS",
    "SPACER_MAX_COUNT",
    "SPACER_STEP_MM",
    "MemberSpec",
    "RSParams",
    "RSProfileSchedule",
]
