# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Reference accessory models for the TK Racing Pro ecosystem.

These are simplified, approximately dimensioned models of the TK Racing accessories
sold alongside the Pro Rig and Elite Rig.  They document the accessory family,
support layout studies and are intended to drive the future interactive viewer
(show/hide toggles).  They are **not** dimensionally certified and should not be
used for fabrication without measuring the real parts.

Where Micro Center publishes overall dimensions those numbers are used as
parameters; where only product photos are available the proportions are estimated
from the photos and called out in each docstring.

Catalog facts and source links live in ``docs/PRODUCT_RESEARCH.md``.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass

from build123d import (
    Align,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    Cylinder,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    RectangleRounded,
    Sphere,
    extrude,
    fillet,
)

from .profiles import profile_4040, profile_4080


def _placed(shape, origin, ex, ey, ez):
    """Return ``shape`` placed in the rigid frame (origin, ex, ey, ez)."""
    from OCP.gp import gp_Trsf
    from OCP.TopLoc import TopLoc_Location

    trsf = gp_Trsf()
    trsf.SetValues(
        ex[0], ey[0], ez[0], origin[0],
        ex[1], ey[1], ez[1], origin[1],
        ex[2], ey[2], ez[2], origin[2],
    )
    return shape.moved(Location(TopLoc_Location(trsf)))


def _rod(points, radius: float) -> list[Part]:
    """Cylinder segments with ball joints along a polyline (bent tube / handle)."""
    parts: list[Part] = []
    for p0, p1 in itertools.pairwise(points):
        d = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        length = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
        mid = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0, (p0[2] + p1[2]) / 2.0)
        ez = (d[0] / length, d[1] / length, d[2] / length)
        ref = (0.0, 1.0, 0.0) if abs(ez[1]) < 0.9 else (1.0, 0.0, 0.0)
        ex = (
            ref[1] * ez[2] - ref[2] * ez[1],
            ref[2] * ez[0] - ref[0] * ez[2],
            ref[0] * ez[1] - ref[1] * ez[0],
        )
        n = math.sqrt(ex[0] * ex[0] + ex[1] * ex[1] + ex[2] * ex[2])
        ex = (ex[0] / n, ex[1] / n, ex[2] / n)
        ey = (
            ez[1] * ex[2] - ez[2] * ex[1],
            ez[2] * ex[0] - ez[0] * ex[2],
            ez[0] * ex[1] - ez[1] * ex[0],
        )
        parts.append(_placed(Cylinder(radius=radius, height=length), mid, ex, ey, ez))
        parts.append(Sphere(radius=radius).translate(p0))
        parts.append(Sphere(radius=radius).translate(p1))
    return parts


@dataclass(frozen=True)
class AccessorySpec:
    """Catalog entry describing one accessory."""

    key: str
    name: str
    microcenter_product_id: str | None
    status: str  # "modelled (approx)" | "photo only"
    dimensions_mm: str
    notes: str


ACCESSORY_CATALOG: tuple[AccessorySpec, ...] = (
    AccessorySpec(
        "keyboard-tray",
        "TK Racing Simulator Keyboard Tray - Tony Kanaan Edition",
        "682566",
        "modelled (approx)",
        "573 x 189 x 120",
        "Green or black anodized tray with adjustable side mount, Tony Kanaan signature.",
    ),
    AccessorySpec(
        "mouse-tray",
        "TK Racing Racing Mouse Tray - Tony Kanaan Edition",
        "682569",
        "modelled (approx)",
        "300 x 240 x 4 pad",
        "Black or green pad tray with two button-head screws and mount bracket.",
    ),
    AccessorySpec(
        "cup-holder",
        "TK Racing Cup Holder - Tony Kanaan Edition",
        "682567",
        "modelled (approx)",
        "O90 x 120, tab 40 x 100",
        "Black anodized cup cylinder with 3-hole T-slot mounting tab.",
    ),
    AccessorySpec(
        "phone-holder",
        "TK Racing Phone Holder - Tony Kanaan Edition",
        "682568",
        "modelled (approx)",
        "150 x 85 x 40",
        "Black or green clamp tray with clamp plate and pivot knob.",
    ),
    AccessorySpec(
        "wheel-mount",
        "TK Racing Pro Rig wheel mount plate",
        "642626 (included)",
        "modelled (approx)",
        "approx 576 x 150 x 4",
        "Trapezoid front-mount plate between the uprights: O95 centre bore, radial and "
        "horizontal slots, side cutouts, bolt-on side brackets.",
    ),
    AccessorySpec(
        "bottom-mount-wheel-deck",
        "TK Racing Bottom Mount Wheel Deck",
        "682571",
        "modelled (approx)",
        "approx 440 x 140 x 4",
        "Flat wheelbase deck with rectangular cutouts, multi-brand hole pattern and "
        "bent side mounting wings.",
    ),
    AccessorySpec(
        "monitor-stand",
        "TK Racing Single/Triple Monitor Stand - Tony Kanaan Edition",
        "682564 / 682573 / 682565",
        "modelled (approx)",
        "1410 feet x 1038 deep x 1250 tall (1829 across swung arms)",
        "All-4080 triple monitor stand drawn from the Elite dimension drawing: 850 mm feet "
        "at 1410 overall, two 80 x 40 uprights 1250 tall, 1250 mm middle extrusion between "
        "them (Z 1020..1100) with centre VESA plate, two tapered plan-shaped clamp plates "
        "(left on top, right underneath) clamped with four 90 deg brackets each and pivot "
        "bolts at their rear corner, two 580 mm side arms 20 deg outboard of straight back, "
        "outer 220 mm VESA plates parallel to the arms.",
    ),
    AccessorySpec(
        "pc-shelf",
        "TK Racing Simulator Computer Shelf - Tony Kanaan Edition",
        "682572",
        "modelled (approx)",
        "676 x 288 x 500 (published)",
        "Slotted shelf plate on upright arms; plate modelled 600 x 288 mm on two arms.",
    ),
    AccessorySpec(
        "uprights",
        "TK Racing Pro Rig uprights (pair)",
        "642626 (included)",
        "modelled (approx)",
        "2 x 40 x 80 x 760",
        "Vertical 4080 posts outside the frame; rear face 570 mm from the rear end "
        "(Y = 800..880), carrying the wheel mount plate.",
    ),
    AccessorySpec(
        "side-arm",
        "TK Racing Pro Rig side mount / wheel mount support",
        "642626 (included)",
        "modelled (approx)",
        "600 arm + 153 leg",
        "4080 x 600 arm at Z centre 313 (X = 540..580, Y = 200..800) with a 4040 x 153 "
        "leg to the base rail and a shifter/handbrake top plate.",
    ),
    AccessorySpec(
        "seat-rails",
        "TK Racing Pro Rig seat bracket rails + pull handle",
        "642626 (included)",
        "modelled (approx)",
        "2 x 500 rails, forward handle to Y 550",
        "Two 4040 x 500 seat rails on the base crossmembers (Z = 120..160, X = 40..80 "
        "and 500..540) with three silver 90 deg brackets each (rear and both sides of "
        "the middle crossmember), pivot blocks at Y 432 and a 12 mm pull handle that "
        "sticks 116 mm forward as a horizontal U (crossbar Y = 544, Z = 204).",
    ),
    AccessorySpec(
        "triple-monitor-mount",
        "TK Racing Triple Monitor Stand - Tony Kanaan Edition",
        "682564",
        "photo only",
        "-",
        "Two T-feet, two uprights, crossbar with three VESA plates, black.",
    ),
    AccessorySpec(
        "pista-seat",
        "TK Racing Pista Gaming Racing Seat - Tony Kanaan Edition",
        "642890",
        "photo only",
        "box 559 x 940 x 584 (published)",
        "Fixed-back bucket seat, black with yellow panels and PISTA embroidery.",
    ),
    AccessorySpec(
        "corsa-seat",
        "TK Racing Corsa Gaming Seat - Tony Kanaan Edition",
        "642891",
        "photo only",
        "-",
        "Reclining gaming seat, black/green Tony Kanaan edition.",
    ),
    AccessorySpec(
        "varano-seat",
        "TK Racing Varano Gaming Seat",
        "681742",
        "photo only",
        "531 W x 831 H (published)",
        "Black seat with orange TK accents and harness slots.",
    ),
    AccessorySpec(
        "seat-slider",
        "TK Racing Simulator Seat Slider",
        "681983",
        "modelled (approx)",
        "2 x 44 x 370 tracks (box 406 x 152 x 76)",
        "Universal dual-lock seat slider pair: 44 x 370 lower channel (Z = 160..172) "
        "and 34 x 330 upper slide (Z = 172..182) on each 4040 seat rail, linked at "
        "their front ends by one slim V-shaped release bar bowing forward to Y ~ 472 "
        "at track level (Z ~ 164..168).",
    ),
    AccessorySpec(
        "seat-brackets",
        "TK Racing Simulator Seat Brackets",
        "681982",
        "photo only",
        "-",
        "Side-mount seat bracket set for 40-series profile.",
    ),
    AccessorySpec(
        "flight-sim-mounts",
        "TK Racing Flight Sim Mounts",
        "686323 / 686324 / 686380 / 686382 / 686383 / 686385",
        "photo only",
        "-",
        "Left/right arm, centre-post, yoke, throttle and joystick mounts for 40-series rigs.",
    ),
)

#: Colourways of the two original TK Racing rigs found in the product research.
RIG_COLORWAYS: dict[str, dict[str, str]] = {
    "pro-black": {
        "name": "TK Racing Pro Rig - Tony Kanaan Edition (black)",
        "frame": "black anodized aluminium",
        "trays": "black",
        "product_id": "642626",
    },
    "elite-green-yellow": {
        "name": "TK Racing Elite Rig - Tony Kanaan Edition (green / yellow)",
        "frame": "green anodized aluminium",
        "trays": "yellow-gold anodized aluminium",
        "product_id": "642625",
    },
}

CDN_BASE = "https://90a1c75758623581b3f8-5c119c3de181c9857fcb2784776b17ef.ssl.cf2.rackcdn.com"


def pro_rig_image_url(n: int) -> str:
    """Micro Center CDN URL of Pro Rig (black) product photo ``n`` (1..5)."""
    return f"{CDN_BASE}/642626_328385_0{n}_front_zoom.jpg"


def elite_rig_image_url(n: int) -> str:
    """Micro Center CDN URL of Elite Rig (green/yellow) product photo ``n`` (1..8)."""
    return f"{CDN_BASE}/642625_328393_0{n}_front_zoom.jpg"


# ---------------------------------------------------------------------------
# Builders (local frame: tray/deck in XY, thickness/height along +Z)
# ---------------------------------------------------------------------------

def build_keyboard_tray(
    length_mm: float = 573.0,
    depth_mm: float = 189.0,
    overall_height_mm: float = 120.0,
    thickness_mm: float = 4.0,
) -> Part:
    """Keyboard tray: flat 573 x 189 x 4 plate with a compact corner clamp bracket.

    Published overall size: 573 W x 189 D x 120 H mm, 2.90 kg - the 120 mm is the
    clamp bracket's span about the tray, not a riser wall.  Product photo
    (keyboard_tray_zoom.jpg): a flat plate with rounded corners, two fixing
    screws on top, and a small sloped clamp ear on the inboard end at the far
    corner reaching ~46 mm past the tray edge and ~40 mm above the tray top,
    with the clamp block hanging ~44 mm below the tray to grip the support
    post/arm.  Origin: inboard-left corner of the tray plate at Z = 0, plate top
    at +Z; the bracket is on the -X end.
    """
    by = depth_mm * 0.70  # bracket sits toward the far edge, as in the photo
    ear_reach, ear_rise = 46.0, 38.0
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RectangleRounded(length_mm, depth_mm, 12.0, align=(Align.MIN, Align.MIN))
        extrude(amount=thickness_mm)
        # small upturned lip along the far edge
        with Locations((length_mm / 2.0 + 6.0, depth_mm - 2.5, thickness_mm + 3.0)):
            Box(length_mm - 24.0, 3.0, 6.0)
        # two fixing screws on the tray top
        for x in (30.0, length_mm - 30.0):
            with Locations((x, depth_mm - 34.0, thickness_mm + 1.5)):
                Cylinder(radius=5.0, height=3.0)
    tray = bp.part
    # clamp ear: sloped flat bar rising from the inboard edge at the far corner
    with BuildPart() as eb:
        with BuildSketch(Plane.XZ):
            Polygon(
                (4.0, thickness_mm),
                (-ear_reach, thickness_mm + ear_rise),
                (-ear_reach, thickness_mm + ear_rise + 16.0),
                (4.0, thickness_mm + 20.0),
                align=None,
            )
        extrude(amount=70.0)
    ear = eb.part.translate((0.0, by + 35.0, 0.0))  # Plane.XZ extrudes toward -Y
    # clamp block under the tray edge (grips the support post / arm)
    clamp = Box(34.0, 70.0, 44.0).translate((-15.0, by, thickness_mm - 22.0))
    return Compound(children=[tray, ear, clamp], label="keyboard-tray")


def build_mouse_tray(
    width_mm: float = 300.0,
    depth_mm: float = 240.0,
    thickness_mm: float = 4.0,
) -> Part:
    """Mouse tray: ~300 x 240 mm pad with edge lip and two button-head screws.

    Micro Center lists width 300 mm and thickness 3 mm; pad depth and bracket are
    estimated from the product photo (the listed 64 mm depth appears to describe
    the mounting lip).  Origin: lower-left corner of the pad at Z = 0.
    """
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RectangleRounded(width_mm, depth_mm, 18.0, align=(Align.MIN, Align.MIN))
        extrude(amount=thickness_mm)
        with Locations((width_mm / 2.0, depth_mm - 4.0, thickness_mm + 7.0)):
            Box(width_mm, thickness_mm, 14.0)
        for x in (width_mm * 0.18, width_mm * 0.82):
            with Locations((x, 34.0, thickness_mm + 2.0)):
                Cylinder(radius=8.0, height=4.0)
        with Locations((width_mm * 0.82, 34.0, -15.0)):
            Cylinder(radius=12.0, height=30.0)
    return bp.part


def build_cup_holder(
    cup_outer_diameter_mm: float = 90.0,
    cup_height_mm: float = 120.0,
    wall_mm: float = 3.0,
    tab_width_mm: float = 40.0,
    tab_height_mm: float = 100.0,
) -> Part:
    """Cup holder: O90 x 120 mm cup cylinder with a 40 x 100 mm 3-hole mount tab.

    Proportions estimated from the product photo and T-slot hardware conventions.
    Origin at the cup bottom centre; the mounting tab rises behind the cup (+Y).
    """
    r = cup_outer_diameter_mm / 2.0
    with BuildPart() as bp:
        with Locations((0, 0, cup_height_mm / 2.0)):
            Cylinder(radius=r, height=cup_height_mm)
        with Locations((0, 0, cup_height_mm - 4.0), (0, 0, 4.0)):
            Cylinder(radius=r + 2.0, height=8.0)
        with Locations((0, 0, (cup_height_mm + wall_mm) / 2.0 + 1.0)):
            Cylinder(
                radius=r - wall_mm,
                height=cup_height_mm - wall_mm + 2.0,
                mode=Mode.SUBTRACT,
            )
        with Locations((0, r - 2.0, cup_height_mm / 2.0 + tab_height_mm / 2.0 + 10.0)):
            Box(tab_width_mm, 4.0, tab_height_mm)
        for z in (cup_height_mm + 28.0, cup_height_mm + 52.0, cup_height_mm + 76.0):
            with Locations((0, r, z)):
                Cylinder(radius=5.0, height=12.0, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
    return bp.part


def build_phone_holder(
    width_mm: float = 150.0,
    depth_mm: float = 85.0,
    thickness_mm: float = 4.0,
) -> Part:
    """Clamp-style phone holder with pivot knob and two-hole mounting ear.

    Approximate proportions from the product photo.  Origin at the lower-left corner
    of the cradle plate.
    """
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RectangleRounded(width_mm, depth_mm, 10.0, align=(Align.MIN, Align.MIN))
        extrude(amount=thickness_mm)
        # cradle lips on three sides
        with Locations((width_mm / 2.0, 4.0, thickness_mm + 10.0)):
            Box(width_mm, thickness_mm, 20.0)
        for x in (4.0, width_mm - 4.0):
            with Locations((x, depth_mm / 2.0, thickness_mm + 8.0)):
                Box(thickness_mm, depth_mm, 16.0)
        # rear mounting ear with two holes
        with Locations((width_mm / 2.0, depth_mm + 24.0, thickness_mm / 2.0)):
            Box(60.0, 56.0, thickness_mm)
        for dx in (-15.0, 15.0):
            with Locations((width_mm / 2.0 + dx, depth_mm + 30.0, 0.0)):
                Cylinder(radius=6.0, height=thickness_mm * 3.0, mode=Mode.SUBTRACT)
        # pivot bolt + knob at the left edge
        for z in (thickness_mm + 10.0, -8.0):
            with Locations((-6.0, depth_mm * 0.6, z)):
                Cylinder(radius=10.0, height=44.0, rotation=(0, 90, 0))
    return bp.part


def build_wheel_mount_plate(
    width_mm: float = 580.0,
    height_mm: float = 160.0,
    top_width_mm: float = 212.0,
    shoulder_height_mm: float = 89.0,
    thickness_mm: float = 4.0,
    center_bore_mm: float = 110.0,
) -> Part:
    """Pro Rig trapezoid wheel mount plate with centre bore, slots and brackets.

    Dimensions pixel-measured from the Micro Center dimension drawing
    (``642626_328385_05_front_zoom.jpg``) and product photo 04: 580 mm bottom
    width (fills between the uprights), 212 mm flat top, 160 mm tall, 89 mm
    straight shoulders, O110 mm centre bore.  Local XY is the plate face, +Z
    thickness, origin at the centre of the bottom edge.
    """
    w2, h, t2 = width_mm / 2.0, height_mm, top_width_mm / 2.0
    sh = shoulder_height_mm
    cy = h * 0.50
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            Polygon(
                (-w2, 0),
                (w2, 0),
                (w2, sh),
                (t2, h),
                (-t2, h),
                (-w2, sh),
                align=None,
            )
        extrude(amount=thickness_mm)
        # centre bore
        with Locations((0, cy, 0)):
            Cylinder(
                radius=center_bore_mm / 2.0,
                height=thickness_mm * 2.0,
                mode=Mode.SUBTRACT,
            )
        # four radial slots around the bore
        for ang in (45.0, 135.0, 225.0, 315.0):
            r = center_bore_mm / 2.0 + 17.0
            x = r * math.cos(math.radians(ang))
            y = cy + r * math.sin(math.radians(ang))
            with Locations((x, y, thickness_mm / 2.0)):
                Box(
                    34.0,
                    12.0,
                    thickness_mm * 2.0,
                    rotation=(0, 0, ang),
                    mode=Mode.SUBTRACT,
                )
        # four horizontal slots each side + two angled side cutouts
        for sx in (-1.0, 1.0):
            for dy in (-45.0, -15.0, 15.0, 45.0):
                with Locations((sx * 115.0, cy + dy, thickness_mm / 2.0)):
                    Box(46.0, 9.0, thickness_mm * 2.0, mode=Mode.SUBTRACT)
            with Locations((sx * 188.0, cy, thickness_mm / 2.0)):
                Box(
                    90.0,
                    56.0,
                    thickness_mm * 2.0,
                    rotation=(0, 0, sx * 22.0),
                    mode=Mode.SUBTRACT,
                )
        # side mounting flanges (behind the plate, +Z local) with two bolt holes each
        for sx in (-1.0, 1.0):
            fx = sx * (w2 - 1.0 - thickness_mm / 2.0)
            with Locations((fx, 46.0, -30.0)):
                Box(thickness_mm, 70.0, 80.0)
            for yy in (30.0, 62.0):
                with Locations((fx, yy, -30.0)):
                    Cylinder(
                        radius=5.0,
                        height=thickness_mm * 3.0,
                        rotation=(0, 90, 0),
                        mode=Mode.SUBTRACT,
                    )
    return bp.part

def build_bottom_mount_wheel_deck(
    width_mm: float = 440.0,
    height_mm: float = 140.0,
    thickness_mm: float = 4.0,
    wing_depth_mm: float = 70.0,
) -> Part:
    """Bottom-mount wheel deck (Micro Center 682571), approximate.

    Flat anodized plate with clipped bottom corners, two rectangular cutouts, a
    universal wheelbase hole pattern and two bent side wings.  Local XY is the plate
    face; the wings bend toward -Z; origin at the centre of the bottom edge.
    """
    w2, h = width_mm / 2.0, height_mm
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            Polygon(
                (-w2, 26.0),
                (-w2 + 30.0, 0),
                (w2 - 30.0, 0),
                (w2, 26.0),
                (w2, h),
                (-w2, h),
                align=None,
            )
        extrude(amount=thickness_mm)
        # rectangular cutouts
        for sx in (-1.0, 1.0):
            with Locations((sx * 150.0, h * 0.54, thickness_mm / 2.0)):
                Box(
                    46.0,
                    30.0,
                    thickness_mm * 2.0,
                    rotation=(0, 0, sx * 18.0),
                    mode=Mode.SUBTRACT,
                )
        # universal wheelbase hole pattern
        holes: list[tuple[float, float]] = []
        for sx in (-1.0, 1.0):
            for dx in (-20.0, 20.0):
                for dy in (-20.0, 20.0):
                    holes.append((sx * 78.0 + dx, h * 0.56 + dy))
        for x in (-42.0, -14.0, 14.0, 42.0):
            holes.append((x, 24.0))
            holes.append((x, h - 24.0))
        for x, y in holes:
            with Locations((x, y, thickness_mm / 2.0)):
                Cylinder(
                    radius=4.5,
                    height=thickness_mm * 2.0,
                    mode=Mode.SUBTRACT,
                )
        # bent side wings (overlapped into the plate edge so the fuse is solid)
        for sx in (-1.0, 1.0):
            with Locations(
                (sx * (w2 - thickness_mm / 2.0), h / 2.0, -wing_depth_mm / 2.0 + thickness_mm / 2.0)
            ):
                Box(thickness_mm + 1.0, h, wing_depth_mm + thickness_mm)
            with Locations((sx * (w2 - 14.0), h / 2.0, -wing_depth_mm + thickness_mm / 2.0)):
                Box(24.0, h, thickness_mm + 1.0)
            for yy in (h * 0.3, h * 0.7):
                with Locations((sx * (w2 - thickness_mm / 2.0), yy, -wing_depth_mm / 2.0)):
                    Cylinder(
                        radius=5.0,
                        height=thickness_mm * 4.0,
                        rotation=(0, 90, 0),
                        mode=Mode.SUBTRACT,
                    )
    return bp.part


def build_uprights(height_mm: float = 760.0, upright_depth_mm: float = 80.0) -> Compound:
    """Pair of Pro Rig upright 4080 posts (40 x 80 x height) either side of the rig.

    Pixel-measured from the side elevation of the dimension drawing: upright rear
    face is 570 mm from the rig rear end (Y = 1450 - 570 = 880), so the 80 mm deep
    posts occupy Y = 800..880; outer faces at X = -40 and 620 give the published
    660 mm overall width.  World/assembly frame; approximate product reconstruction.
    """
    parts = []
    for x0 in (-40.0, 580.0):
        post = _placed(
            profile_4080(height_mm),
            (x0, 880.0, 0.0),
            (0, -1, 0), (1, 0, 0), (0, 0, 1),
        )
        parts.append(post)
    return Compound(children=parts, label="uprights")

def build_side_arm(
    arm_length_mm: float = 600.0,
    arm_z_bottom_mm: float = 273.0,
    leg_height_mm: float = 153.0,
) -> Compound:
    """Pro Rig side mount / wheel mount support arm, world/assembly frame.

    Pixel-measured from the side elevation: the 4080 beam is centred at
    Z = 313 mm (Z = 273..353), 600 mm long, starting at the upright front face
    (Y = 800) and running forward to Y = 200; X = 540..580 flush inside the right
    upright.  The 4040 support leg runs from the base rail top (Z = 120) up to
    the arm underside (Z = 273) at Y = 256..296, with a drilled shifter plate on
    the arm top.
    """
    beam = _placed(
        profile_4080(arm_length_mm),
        (540.0, 800.0 - arm_length_mm, arm_z_bottom_mm),
        (0, 0, 1), (1, 0, 0), (0, 1, 0),
    )
    leg = _placed(
        profile_4040(leg_height_mm),
        (540.0, 260.0, 120.0),
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
    )
    plate_z = arm_z_bottom_mm + 82.0
    plate = Box(110.0, 90.0, 4.0).translate((560.0, 280.0, plate_z))
    for dx in (-35.0, 35.0):
        for dy in (-25.0, 25.0):
            hole = Cylinder(radius=4.5, height=12.0).translate(
                (560.0 + dx, 280.0 + dy, plate_z)
            )
            plate = plate - hole
    return Compound(children=[beam, leg, plate], label="side-arm")

def _seat_pull_handle_parts() -> list[Part]:
    """Pivot blocks + 12 mm forward-sticking U pull handle at the seat rails' front end.

    Side and front elevations of the Pro Rig drawing (tkpro_05) and the product
    photos (tkpro_02): the handle is not an upright arch.  It leaves the rails'
    inner faces at Y ~ 434, Z ~ 204 and sticks 116 mm FORWARD (toward the pedals,
    +Y) as a horizontal U - arms along +Y to Y ~ 530, chamfered corners, and a
    crossbar at Y = 544 spanning the opening (X 82..498), with the pivot blocks
    riding on the rail inner faces at Y 412..452.
    """
    parts: list[Part] = []
    for px in (93.0, 487.0):
        parts.append(Box(26.0, 40.0, 36.0).translate((px, 432.0, 202.0)))
    parts.extend(
        _rod(
            [
                (82.0, 434.0, 204.0),
                (82.0, 530.0, 204.0),
                (94.0, 544.0, 204.0),
                (486.0, 544.0, 204.0),
                (498.0, 530.0, 204.0),
                (498.0, 434.0, 204.0),
            ],
            6.0,
        )
    )
    return parts


def build_seat_pull_handle() -> Compound:
    """Seat pull handle: forward-sticking 12 mm U handle on two pivot blocks.

    Split out of the seat rails so the viewer can show it in black steel, as it
    is on the Elite Rig photos (tkelite_02/05), instead of the rails' green.
    Pivot blocks on the rails' inner faces at Y = 432 (Z 184..220); the U arms
    run along +Y at Z = 204 from Y 434 to a crossbar at Y 544 (top Z = 210), so
    the handle projects forward past the rails' front end (Y = 500) instead of
    standing straight up.
    """
    return Compound(children=_seat_pull_handle_parts(), label="seat-pull-handle")


def build_seat_rails(length_mm: float = 500.0, include_handle: bool = True) -> Compound:
    """Pro Rig / Elite seat bracket rails, corner brackets and U pull handle.

    World/assembly frame, traced from the product photos (tkpro_02, tkelite_05/07).
    The two 4040 x 500 seat rails sit on top of the base crossmembers at
    Z = 120..160, X = 40..80 and 500..540, running from the rear end (Y = 0) to
    Y = 500.  Each rail is tied to the base rail top with three silver 90-degree
    brackets (rear crossmember plus both sides of the middle crossmember).  The
    12 mm pull handle leaves pivot blocks on the rails' inner faces at Y = 432,
    Z = 204 and sticks FORWARD (+Y) as a horizontal U: arms to Y ~ 530, crossbar
    at Y = 544 (top Z = 210), i.e. 116 mm past the rails' front end.  Pass
    ``include_handle=False`` for the rails + brackets only (the viewer puts the
    handle in the black ``seat_sliders`` node with the slider hardware).
    """
    parts: list[Part] = []
    for side, x0 in ((-1.0, 40.0), (1.0, 500.0)):
        parts.append(
            _placed(
                profile_4040(length_mm),
                (x0, length_mm, 120.0),
                (1, 0, 0), (0, 0, 1), (0, -1, 0),
            )
        )
        # silver 90-degree brackets in the corner between the base rail top and
        # the seat rail's outer face
        bx = 38.0 if side < 0 else 542.0  # vertical leg against the seat rail
        hx = 23.0 if side < 0 else 557.0  # horizontal leg on the base rail top
        for y in (62.0, 436.0, 504.0):
            parts.append(Box(4.0, 30.0, 26.0).translate((bx, y, 133.0)))
            parts.append(Box(34.0, 30.0, 4.0).translate((hx, y, 122.0)))
    if include_handle:
        parts.extend(_seat_pull_handle_parts())
    return Compound(children=parts, label="seat-rails")


def build_seat_sliders() -> Compound:
    """TK Racing seat slider pair with the front release bar (approx.), world frame.

    Two telescoping black steel tracks sitting on the 4040 seat rails, as fitted
    in the Elite Rig photos (tkelite_04/05/07): each has a 44 x 370 mm fixed
    lower channel (Z = 160..172) and a 34 x 330 mm upper slide (Z = 172..182).
    The slides are released together by ONE slim 9 mm bar linking the front ends
    of both sliders: it spans the seat opening from the inner face of one slider
    to the other (X = 82..498) at the sliders' front end (Y ~ 420) and bows
    gently forward to Y ~ 472 at the centre, sitting down at track level
    (Z ~ 164..168) - nothing stands up off the sliders.
    """
    parts: list[Part] = []
    for xc in (60.0, 520.0):
        parts.append(Box(44.0, 370.0, 12.0).translate((xc, 250.0, 166.0)))
        parts.append(Box(34.0, 330.0, 10.0).translate((xc, 245.0, 177.0)))
    # V-shaped release bar joining the two sliders' front ends
    parts.extend(
        _rod(
            [
                (82.0, 416.0, 168.0),
                (290.0, 472.0, 164.0),
                (498.0, 416.0, 168.0),
            ],
            4.5,
        )
    )
    return Compound(children=parts, label="seat-sliders")

def build_pc_shelf() -> Compound:
    """Elite-Rig computer shelf: slotted 600 x 288 mm plate on two bracket arms.

    Published overall envelope 676 x 288 x 500 mm; the shelf plate is modelled at
    Z = 500..504 above the wheel deck with two vertical support arms down to the
    top plate level.  World/assembly frame, approximate.
    """
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RectangleRounded(600.0, 288.0, 12.0, align=(Align.MIN, Align.MIN))
        extrude(amount=4.0)
        for yy in (44.0, 104.0, 184.0, 244.0):
            for cx in (175.0, 425.0):
                with Locations((cx, yy, 2.0)):
                    Box(210.0, 10.0, 8.0, mode=Mode.SUBTRACT)
    plate = _placed(bp.part, (-10.0, 1150.0, 500.0), (1, 0, 0), (0, 1, 0), (0, 0, 1))
    arms = [
        Box(4.0, 90.0, 330.0).translate((x, 1250.0, 335.0))
        for x in (80.0, 500.0)
    ]
    return Compound(children=[plate, *arms], label="pc-shelf")


def _vesa_plate(
    size_mm: float = 220.0,
    vesa_mm: float = 100.0,
    vesa_outer_mm: float = 200.0,
    thickness_mm: float = 4.0,
) -> Part:
    """Square VESA 100/200 mounting plate in local XY (centred), centred on Z.

    Traced from the product photos: 220 mm square (200 mm VESA pattern fits at
    +/-100 mm), rounded corners, a concave radius-55 scallop centred on each side
    (80 mm wide, 18 mm deep), corner/edge holes plus the 100 x 100 and
    200 x 200 VESA hole squares.
    """
    half = size_mm / 2.0
    scallop_r = 55.0
    scallop_off = half + 37.0  # chord 80 mm, sagitta 18 mm
    with BuildPart() as bp:
        with BuildSketch(Plane.XY):
            RectangleRounded(size_mm, size_mm, 10.0)
            for sx, sy in ((0.0, 1.0), (0.0, -1.0), (1.0, 0.0), (-1.0, 0.0)):
                with Locations((sx * scallop_off, sy * scallop_off)):
                    Circle(scallop_r, mode=Mode.SUBTRACT)
        extrude(amount=thickness_mm)
        # VESA 200 and 100 hole squares
        for sq, dia in ((vesa_outer_mm, 7.0), (vesa_mm, 8.5)):
            for sx in (-1.0, 1.0):
                for sy in (-1.0, 1.0):
                    with Locations((sx * sq / 2.0, sy * sq / 2.0, thickness_mm / 2.0)):
                        Cylinder(radius=dia / 2.0, height=thickness_mm * 3.0, mode=Mode.SUBTRACT)
        # extra perimeter holes flanking the scallops (as on the product plates)
        for hx, hy in (
            (32.0, 84.0), (-32.0, 84.0), (32.0, -84.0), (-32.0, -84.0),
            (84.0, 32.0), (84.0, -32.0), (-84.0, 32.0), (-84.0, -32.0),
        ):
            with Locations((hx, hy, thickness_mm / 2.0)):
                Cylinder(radius=3.25, height=thickness_mm * 3.0, mode=Mode.SUBTRACT)
    return bp.part.translate((0.0, 0.0, -thickness_mm / 2.0))


def _clamp_plate(center_x_mm: float, rear_y_mm: float, side: float, thickness_mm: float = 6.0) -> Part:
    """Tapered clamp plate that bolts to the rear face of the middle extrusion.

    Outline traced from the plan view of the Elite Rig dimension drawing
    (5.0 mm/px): a 150 mm wide flag flat against the beam's rear face that
    tapers back to the arm-pivot corner 130 mm behind the beam and 30 mm
    outboard of the beam's end, with the inner shoulder 35 mm behind the beam.
    ``side = -1`` is the left/top plate, ``side = +1`` the right/bottom plate
    (mirrored about ``center_x_mm``).  Local part frame: outline in XY, 0..t in Z.
    """
    r = rear_y_mm
    pts = [
        (center_x_mm + side * 700.0, r),
        (center_x_mm + side * 550.0, r),
        (center_x_mm + side * 552.0, r - 35.0),
        (center_x_mm + side * 730.0, r - 130.0),
    ]
    pivot = pts[3]
    shoulder = pts[2]
    with BuildPart() as bp:
        with BuildSketch(Plane.XY) as sk:
            Polygon(*pts, align=None)
            pick = [
                v
                for v in sk.vertices()
                if (abs(v.X - pivot[0]) < 1.0 and abs(v.Y - pivot[1]) < 1.0)
                or (abs(v.X - shoulder[0]) < 1.0 and abs(v.Y - shoulder[1]) < 1.0)
            ]
            fillet(pick, radius=10.0)
        extrude(amount=thickness_mm)
    return bp.part


def build_monitor_stand(
    center_x_mm: float = 290.0,
    height_mm: float = 1250.0,
    beam_z_bottom_mm: float = 1020.0,
    beam_height_mm: float = 80.0,
    upright_y_mm: float = 1015.0,
    overall_width_mm: float = 1410.0,
    middle_beam_length_mm: float = 1250.0,
    foot_length_mm: float = 850.0,
    side_arm_length_mm: float = 580.0,
    side_arm_angle_deg: float = 20.0,
    pivot_from_arm_end_mm: float = 95.0,
    plate_center_from_arm_end_mm: float = 285.0,
    plate_size_mm: float = 220.0,
) -> Compound:
    """TK Racing triple monitor stand built from 4080 extrusions, all-4080 frame.

    Laid out from the Elite Rig dimension drawing (plan + side elevations) and
    the product photos.  World/assembly frame (X across, Y from the seat end,
    Z up), around the rig centre X = 290:

    * two 850 mm feet on the floor, 80 wide x 40 tall, centred under the
      uprights at X = 290 +/- 665 so their outer faces span the 1410 overall
      width; feet run from ``upright_y + 425`` to ``upright_y - 425``;
    * two 4080 uprights (80 mm face across X, 40 mm face along Y) standing on
      the feet, 1210 mm long, top at 1250 mm, Y = 995..1035;
    * the middle extrusion: one 4080 beam 1250 mm long between the uprights'
      inner faces (clear width between the 80 mm feet), 40 mm deep (flush with
      the uprights) x 80 mm tall, Z = 1020..1100, carrying the centre 220 mm
      VESA plate at its middle (drivers side, facing -Y);
    * two tapered clamp plates traced from the plan drawing - one on TOP of the
      middle extrusion at the left end (Z = 1100..1106), one on the BOTTOM at
      the right end (Z = 1014..1020).  Each plate lies flat along the beam's
      rear face, extends 130 mm backward to the pivot corner, and is clamped to
      the beam's rear face with four 90-degree brackets (two either side of the
      plate at X = 290 -/+ 676 and 290 -/+ 576, i.e. 100 mm apart);
    * two 4080 side arms, 580 mm long, 40 mm wide x 80 mm tall, Z = 1020..1100
      (level with the beam): each arm's inboard end is tucked under (left) or
      over (right) its clamp plate, bolted through it and pivoting on the
      vertical bolt at the plate's rear corner.  The arm runs 20 deg outboard
      of straight back (the 110 deg angle on the drawing), 95 mm of its length
      inboard of the pivot;
    * the two outer 220 x 220 VESA plates (VESA 100/200 hole squares, concave
      side scallops) mounted parallel to their arms on the driver-facing side,
      centred 285 mm from the arm's inboard end (190 mm outboard of the pivot).
    """
    parts: list[Part] = []
    half_overall = overall_width_mm / 2.0
    upright_half = half_overall - 40.0  # upright centres at +/- 665
    rear_y = upright_y_mm - 20.0  # beam / upright rear faces
    z_bottom = beam_z_bottom_mm
    z_top = z_bottom + beam_height_mm
    z_mid = z_bottom + beam_height_mm / 2.0
    foot_rear_y = upright_y_mm + foot_length_mm / 2.0

    # feet (4080 lying flat, 80 across X x 40 tall) and uprights (turned 90 deg:
    # 80 across X x 40 deep, Y = 995..1035)
    for side in (-1.0, 1.0):
        xc = center_x_mm + side * upright_half
        parts.append(
            _placed(
                profile_4080(foot_length_mm),
                (xc - 40.0, foot_rear_y, 0.0),
                (1, 0, 0), (0, 0, 1), (0, -1, 0),
            )
        )
        parts.append(
            _placed(
                profile_4080(height_mm - 40.0),
                (xc - 40.0, upright_y_mm - 20.0, 40.0),
                (1, 0, 0), (0, 1, 0), (0, 0, 1),
            )
        )

    # middle extrusion (centre bracket): 4080 x 1250 between the uprights,
    # local x(80) -> Z, local y(40) -> Y, local z(length) -> -X
    parts.append(
        _placed(
            profile_4080(middle_beam_length_mm),
            (center_x_mm + middle_beam_length_mm / 2.0, rear_y, z_bottom),
            (0, 0, 1), (0, 1, 0), (-1, 0, 0),
        )
    )

    # centre VESA plate on the beam's rear (driver) face
    parts.append(
        _placed(
            _vesa_plate(plate_size_mm),
            (center_x_mm, rear_y - 2.0, z_mid),
            (1, 0, 0), (0, 0, 1), (0, -1, 0),
        )
    )

    ang = math.radians(side_arm_angle_deg)
    s, c = math.sin(ang), math.cos(ang)

    for side, plate_z in ((-1.0, z_top + 6.0), (1.0, z_bottom - 6.0)):
        top_plate = side < 0
        # clamp plate (left: on top of the beam, right: under the beam)
        parts.append(_clamp_plate(center_x_mm, rear_y, side).translate((0.0, 0.0, plate_z - 6.0)))

        # four 90-degree brackets clamping the plate to the beam's rear face:
        # two in the wedge between plate and beam, two on the outer face
        for bx in (center_x_mm + side * 676.0, center_x_mm + side * 576.0):
            if top_plate:
                wedge_z, outer_z = z_top, z_top + 6.0
                zs = -1.0  # wedge extends below the plate, outer brackets sit above
            else:
                wedge_z, outer_z = z_bottom, z_bottom - 6.0
                zs = 1.0  # wedge extends above the plate, outer brackets hang below
            for base_z, sign in ((wedge_z, zs), (outer_z, -zs)):
                # horizontal leg on the plate face, vertical leg on the beam's rear face
                parts.append(
                    Box(26.0, 24.0, 4.0).translate((bx, rear_y - 12.0, base_z + sign * 2.0))
                )
                parts.append(
                    Box(26.0, 4.0, 24.0).translate((bx, rear_y - 2.0, base_z + sign * 12.0))
                )
            # bolt head / stud on the outer bracket leg
            parts.append(
                Cylinder(radius=4.5, height=8.0).translate(
                    (bx, rear_y - 12.0, outer_z - zs * 4.0)
                )
            )

        # side arm: inboard end 95 mm behind the pivot corner, outboard end 580 mm on
        dx, dy = side * s, -c
        pivot_x, pivot_y = center_x_mm + side * 730.0, rear_y - 130.0
        in_x = pivot_x - dx * pivot_from_arm_end_mm
        in_y = pivot_y - dy * pivot_from_arm_end_mm
        ey = (dy, -dx, 0.0)
        parts.append(
            _placed(
                profile_4080(side_arm_length_mm),
                (in_x - ey[0] * 20.0, in_y - ey[1] * 20.0, z_bottom),
                (0, 0, 1), ey, (dx, dy, 0.0),
            )
        )
        # pivot bolt through plate and arm end
        parts.append(
            Cylinder(radius=6.0, height=beam_height_mm + 16.0).translate(
                (pivot_x, pivot_y, z_bottom - 2.0)
            )
        )

        # outer VESA plate parallel to the arm on the driver-facing side
        nx, ny = -side * c, -s
        t = plate_center_from_arm_end_mm
        parts.append(
            _placed(
                _vesa_plate(plate_size_mm),
                (in_x + dx * t + nx * 22.0, in_y + dy * t + ny * 22.0, z_mid),
                (0, 0, 1), (ny, -nx, 0.0), (nx, ny, 0.0),
            )
        )

    return Compound(children=parts, label="monitor-stand")

def build_accessories() -> dict[str, Part | Compound]:
    """Build every modelled accessory in its local frame, keyed by catalog key."""
    return {
        "keyboard-tray": build_keyboard_tray(),
        "mouse-tray": build_mouse_tray(),
        "cup-holder": build_cup_holder(),
        "phone-holder": build_phone_holder(),
        "wheel-mount": build_wheel_mount_plate(),
        "bottom-mount-wheel-deck": build_bottom_mount_wheel_deck(),
        "monitor-stand": build_monitor_stand(),
        "uprights": build_uprights(),
        "side-arm": build_side_arm(),
        "seat-rails": build_seat_rails(),
        "seat-slider": build_seat_sliders(),
        "pc-shelf": build_pc_shelf(),
    }


__all__ = [
    "ACCESSORY_CATALOG",
    "CDN_BASE",
    "RIG_COLORWAYS",
    "AccessorySpec",
    "build_accessories",
    "build_bottom_mount_wheel_deck",
    "build_cup_holder",
    "build_keyboard_tray",
    "build_monitor_stand",
    "build_mouse_tray",
    "build_pc_shelf",
    "build_phone_holder",
    "build_seat_pull_handle",
    "build_seat_rails",
    "build_seat_sliders",
    "build_side_arm",
    "build_uprights",
    "build_wheel_mount_plate",
    "elite_rig_image_url",
    "pro_rig_image_url",
]
