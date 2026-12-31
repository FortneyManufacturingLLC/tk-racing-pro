# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Parameters for the TK Racing Pro.

Every dimension the geometry depends on lives here so a new rig configuration is
an entry in ``VARIANTS``, not a second copy of the model.  Units are millimetres;
angles are degrees.  The assembly frame matches the Fusion 360 design capture in
``reference/fusion-v1.0/Sim Rig.step``: +X across the rig (left to right), +Y from
the pedal end to the wheel-deck end, +Z up, origin at the front-left-bottom corner
of the 40120 base frame.
"""
from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Extrusion profiles (cross-section outside dimensions; lengths are per member)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProfileSpec:
    """Outside envelope and cross-sectional area of one T-slot profile."""

    name: str
    width_mm: float
    height_mm: float
    section_area_mm2: float


PROFILES: dict[str, ProfileSpec] = {
    # 4-slot 40-series square section: true 40 x 40 mm member (1 module of the
    # 40120 family).  The Fusion capture's crossbar had been imported at 96.731 %
    # scale (38.693 mm); see README.md "4040 scale correction".
    "4040": ProfileSpec("4040", 40.0, 40.0, 666.033071),
    # 6-slot 40 x 80 member of the same 40-series family (2 modules).
    "4080": ProfileSpec("4080", 80.0, 40.0, 1262.264889),
    # 8-slot 40 x 120 base-frame rail (3 modules).
    "40120": ProfileSpec("40120", 120.0, 40.0, 1858.385596),
}


# ---------------------------------------------------------------------------
# Aluminium plates
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MountPlateParams:
    """6.35 mm (1/4") wheel/pedal mounting plate, 2 off."""

    width_mm: float = 118.9
    height_mm: float = 154.3
    thickness_mm: float = 6.35
    corner_radius_mm: float = 15.0
    hole_diameter_mm: float = 6.35
    hole_positions_mm: tuple[tuple[float, float], ...] = (
        (15.0, 20.0),
        (15.0, 134.3),
        (39.45, 54.3),
        (79.45, 54.3),
        (103.9, 20.0),
        (103.9, 134.3),
    )


@dataclass(frozen=True)
class SlotParams:
    """Obround slot: centre, distance between arc centres, width and axis."""

    center_mm: tuple[float, float]
    span_mm: float
    width_mm: float = 10.0
    axis: str = "x"  # "x" = horizontal, "y" = vertical


@dataclass(frozen=True)
class SidePlateParams:
    """10 mm wheel-deck side plate, 2 off (left and right are not mirrored)."""

    length_mm: float = 360.0
    height_mm: float = 160.0
    thickness_mm: float = 10.0
    #: Height of the horizontal underside of the top band.
    shoulder_height_mm: float = 120.0
    #: Rounded lobe hanging below the shoulder (absolute plate coordinates).
    notch_center_mm: tuple[float, float] = (40.0, 80.0)
    notch_radius_mm: float = 12.5
    #: Angle from +U at which the notch's right tangent line rises to the shoulder.
    notch_exit_angle_deg: float = 65.0
    #: Large radius of the rear heel.
    heel_corner_radius_mm: float = 20.0
    #: Inclination of the rear diagonal from the shoulder down to the heel.
    heel_line_angle_deg: float = 60.0
    hole_diameter_mm: float = 10.0
    hole_positions_mm: tuple[tuple[float, float], ...] = (
        (20.0, 140.0),
        (60.0, 140.0),
        (340.0, 20.0),
        (340.0, 140.0),
    )
    slots: tuple[SlotParams, ...] = (
        # left vertical slot (30 mm overall)
        SlotParams((40.0, 90.0), 20.0, 10.0, "y"),
        # six top-row horizontal slots at V = 140
        SlotParams((110.0, 140.0), 20.0, 10.0, "x"),
        SlotParams((150.0, 140.0), 20.0, 10.0, "x"),
        SlotParams((190.0, 140.0), 20.0, 10.0, "x"),
        SlotParams((230.0, 140.0), 20.0, 10.0, "x"),
        SlotParams((270.0, 140.0), 20.0, 10.0, "x"),
        SlotParams((310.0, 140.0), 20.0, 10.0, "x"),
        # right vertical slot (50 mm overall)
        SlotParams((340.0, 80.0), 40.0, 10.0, "y"),
    )


@dataclass(frozen=True)
class TopPlateParams:
    """10 mm wheel-deck top plate, 1 off."""

    length_mm: float = 600.0
    depth_mm: float = 360.0
    thickness_mm: float = 10.0
    corner_hole_diameter_mm: float = 8.0
    corner_hole_positions_mm: tuple[tuple[float, float], ...] = (
        (30.0, 20.0),
        (30.0, 340.0),
        (570.0, 20.0),
        (570.0, 340.0),
    )
    slots: tuple[SlotParams, ...] = (
        # two vertical lights each side (130 mm overall)
        SlotParams((30.0, 100.0), 120.0, 10.0, "y"),
        SlotParams((30.0, 260.0), 120.0, 10.0, "y"),
        SlotParams((570.0, 100.0), 120.0, 10.0, "y"),
        SlotParams((570.0, 260.0), 120.0, 10.0, "y"),
        # four rows of two horizontal mounting slots (230 mm overall)
        SlotParams((180.0, 100.0), 220.0, 10.0, "x"),
        SlotParams((420.0, 100.0), 220.0, 10.0, "x"),
        SlotParams((180.0, 160.0), 220.0, 10.0, "x"),
        SlotParams((420.0, 160.0), 220.0, 10.0, "x"),
        SlotParams((180.0, 240.0), 220.0, 10.0, "x"),
        SlotParams((420.0, 240.0), 220.0, 10.0, "x"),
        SlotParams((180.0, 300.0), 220.0, 10.0, "x"),
        SlotParams((420.0, 300.0), 220.0, 10.0, "x"),
    )


MOUNT_PLATE = MountPlateParams()
SIDE_PLATE = SidePlateParams()
TOP_PLATE = TopPlateParams()


# ---------------------------------------------------------------------------
# Rig layout
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CrossmemberParams:
    """One 40120 crossmember spanning between the side rails."""

    center_x_mm: float
    center_y_mm: float
    length_mm: float


@dataclass(frozen=True)
class DeckCrossbarParams:
    """One 4040 crossbar underneath the wheel deck."""

    center_y_mm: float
    center_z_mm: float
    length_mm: float


@dataclass(frozen=True)
class RigParams:
    """Dimensions and placement of the complete sim rig."""

    # --- base frame: two 1450 mm 40120 rails, three 500 mm 40120 crossmembers
    rail_profile: str = "40120"
    rail_length_mm: float = 1450.0
    rail_height_mm: float = 120.0
    frame_width_mm: float = 580.0  # outside X, left rail 0..40, right rail 540..580
    crossmember_profile: str = "40120"
    crossmembers: tuple[CrossmemberParams, ...] = (
        CrossmemberParams(center_x_mm=290.0, center_y_mm=20.0, length_mm=500.0),
        CrossmemberParams(center_x_mm=290.0, center_y_mm=470.0, length_mm=500.0),
        CrossmemberParams(center_x_mm=290.0, center_y_mm=1430.0, length_mm=500.0),
    )

    # --- wheel deck box: two side plates from the floor up to the top plate
    deck_y0_mm: float = 1090.0
    deck_depth_mm: float = 360.0
    deck_shoulder_height_mm: float = 160.0  # underside of the top plate
    deck_side_thickness_mm: float = 10.0  # side plates sit outside the 580 rails
    deck_crossbar_profile: str = "4040"
    deck_crossbars: tuple[DeckCrossbarParams, ...] = (
        DeckCrossbarParams(center_y_mm=1110.0, center_z_mm=140.0, length_mm=580.0),
        DeckCrossbarParams(center_y_mm=1430.0, center_z_mm=140.0, length_mm=580.0),
    )

    # --- mounting plates (same part, two orientations)
    mount_plate_horizontal_min_mm: tuple[float, float, float] = (230.55, 1195.7, 143.65)
    mount_plate_vertical_min_mm: tuple[float, float, float] = (40.0, 53.67, -34.3)


VARIANTS: dict[str, RigParams] = {
    "standard": RigParams(),
}
