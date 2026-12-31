# SPDX-License-Identifier: CERN-OHL-S-2.0
"""eRacing-Lab RS ULTIMATE Gen 2 (full kit) assembly geometry.

Two assembly views are provided in the centred frame described in
:mod:`tk_racing_pro.rs_params` (+X right/across, +Y rear, +Z up, origin at the
centre of the aluminium bottom layer on the ground):

* :func:`build_rs_platform_instances` / :func:`build_rs_platform_assembly` -
  the aluminium extrusion platform only ("all its aluminium extrusion stuff"):
  the ten cut members A-E, the corner brackets and the countersunk E-rail
  holes from the official RS COMPETITION profile drawings.
* :func:`build_rs_instances` / :func:`build_rs_assembly` - the complete
  mechanical RS ULTIMATE Gen 2: platform + sliding plates, slick tyres,
  suspension pucks, Omni Pod, pivot bridge, 7 actuators and their mounts.
  ``include_electronics=True`` adds the controller, 7 servo drivers and power
  unit as a separate display layout behind the platform.
"""
from __future__ import annotations

from dataclasses import dataclass

from build123d import Compound, Cylinder, Location, Part, Pos, Rot
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from .profiles import extrude_profile
from .rs_params import RS, RSParams, RSProfileSchedule
from .rs_parts import (
    build_amc_controller,
    build_corner_bracket,
    build_omni_pod,
    build_pivot_bridge,
    build_power_unit,
    build_rs_actuator,
    build_servo_driver,
    build_slick_tire,
    build_sliding_plate,
    build_surge_riser,
    build_suspension_puck,
    build_tl_clevis,
    build_tl_saddle,
)

# Rigid transform frames: (ex, ey, ez) are the world images of local x, y, z.
_ALONG_X = ((0, 1, 0), (0, 0, 1), (1, 0, 0))  # 40120 / 40160 flat, length -> +X
_ALONG_Y_4080 = ((-1, 0, 0), (0, 0, 1), (0, 1, 0))  # 4080 flat, length -> +Y
_IDENTITY = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


def _placed(shape: Part, origin, ex, ey, ez) -> Part:
    """Return ``shape`` moved by the rigid frame (origin, ex, ey, ez)."""
    trsf = gp_Trsf()
    trsf.SetValues(
        ex[0], ey[0], ez[0], origin[0],
        ex[1], ey[1], ez[1], origin[1],
        ex[2], ey[2], ez[2], origin[2],
    )
    return shape.moved(Location(TopLoc_Location(trsf)))


def _part_key(profile: str, length_mm: float) -> str:
    return f"extrusion-{profile}-{length_mm:g}"


@dataclass(frozen=True)
class RSInstance:
    """One placed solid in the RS ULTIMATE assembly."""

    name: str
    part_key: str
    group: str
    body: Part


# ---------------------------------------------------------------------------
# Bottom-layer layout helpers (shared by extrusions, brackets, plates)
# ---------------------------------------------------------------------------


def sled_y_ranges(p: RSParams = RS) -> list[tuple[float, float]]:
    """Y ranges of the four A sleds: front outer, front inner, rear inner, rear outer."""
    sch = p.profiles
    half_l = sch.bottom_length_mm / 2.0
    gap = sch.sled_pair_gap_mm
    beam = 120.0
    front_outer = (-half_l, -half_l + beam)
    front_inner = (front_outer[1] + gap, front_outer[1] + gap + beam)
    rear_outer = (half_l - beam, half_l)
    rear_inner = (rear_outer[0] - gap - beam, rear_outer[0] - gap)
    return [front_outer, front_inner, rear_inner, rear_outer]


def _bracket_placements(p: RSParams = RS) -> list[tuple[float, float, tuple[float, float], tuple[float, float]]]:
    """(x, y, u, v) for the 8 brackets drawn in the official top view."""
    sch = p.profiles
    c_half_outer = sch.c_rail_gap_mm / 2.0 + 80.0  # 330
    c_half_inner = sch.c_rail_gap_mm / 2.0  # 250
    inner_y = sch.inner_span_mm / 2.0  # 415
    b_half = sch.b_cross_width_mm / 2.0  # 80
    return [
        # C rail ends against the inner A beams (outside of each C)
        (-c_half_outer, -inner_y, (-1.0, 0.0), (0.0, 1.0)),
        (c_half_outer, -inner_y, (0.0, 1.0), (1.0, 0.0)),
        (-c_half_outer, inner_y, (-1.0, 0.0), (0.0, -1.0)),
        (c_half_outer, inner_y, (1.0, 0.0), (0.0, -1.0)),
        # B crossmember ends against the inner faces of the C rails
        (-c_half_inner, -b_half, (-1.0, 0.0), (0.0, -1.0)),
        (-c_half_inner, b_half, (-1.0, 0.0), (0.0, 1.0)),
        (c_half_inner, -b_half, (1.0, 0.0), (0.0, -1.0)),
        (c_half_inner, b_half, (1.0, 0.0), (0.0, 1.0)),
    ]


# ---------------------------------------------------------------------------
# Platform (aluminium extrusions + brackets)
# ---------------------------------------------------------------------------


def build_rs_platform_instances(p: RSParams = RS) -> list[RSInstance]:
    """The 10 cut extrusions + 8 modelled corner brackets, fully placed."""
    sch: RSProfileSchedule = p.profiles
    h = p.member_h_mm
    instances: list[RSInstance] = []

    # --- A: four 40120 x 1100 sled beams (bottom layer, Z 0..40) ---------
    for idx, (y0, y1) in enumerate(sled_y_ranges(p)):
        name = ("front-outer", "front-inner", "rear-inner", "rear-outer")[idx]
        body = _placed(
            extrude_profile("40120", sch.sled_length_mm),
            (-sch.bottom_width_mm / 2.0, y0, 0.0),
            *_ALONG_X,
        )
        instances.append(
            RSInstance(f"bottom-sled-{name}", _part_key("40120", sch.sled_length_mm), "bottom", body)
        )

    # --- B: 40160 x 500 centre crossmember (Z 0..40) ----------------------
    body = _placed(
        extrude_profile("40160", sch.b_cross_length_mm),
        (-sch.b_cross_length_mm / 2.0, -sch.b_cross_width_mm / 2.0, 0.0),
        *_ALONG_X,
    )
    instances.append(
        RSInstance("bottom-crossmember-B", _part_key("40160", sch.b_cross_length_mm), "bottom", body)
    )

    # --- C: two 4080 x 830 longitudinal rails (Z 0..40) -------------------
    inner_y = sch.inner_span_mm / 2.0
    c_outer = sch.c_rail_gap_mm / 2.0 + 80.0
    for side, x_max in (("left", -sch.c_rail_gap_mm / 2.0), ("right", c_outer)):
        body = _placed(
            extrude_profile("4080", sch.inner_span_mm),
            (x_max, -inner_y, 0.0),
            *_ALONG_Y_4080,
        )
        instances.append(
            RSInstance(f"bottom-rail-C-{side}", _part_key("4080", sch.inner_span_mm), "bottom", body)
        )

    # --- D: two 40160 x 930 upper-layer cross beams (Z 90..130) -----------
    d_span = sch.d_beam_gap_mm / 2.0 + sch.d_beam_width_mm / 2.0  # 530
    for side, y_center in (("front", -d_span), ("rear", d_span)):
        body = _placed(
            extrude_profile("40160", sch.d_beam_length_mm),
            (-sch.d_beam_length_mm / 2.0, y_center - sch.d_beam_width_mm / 2.0, p.z_d_top_mm - h),
            *_ALONG_X,
        )
        instances.append(
            RSInstance(f"upper-beam-D-{side}", _part_key("40160", sch.d_beam_length_mm), "upper", body)
        )

    # --- E: two 4080 x 1220 upper-layer rails (Z 130..170) ----------------
    e_half_len = sch.e_rail_length_mm / 2.0  # 610
    for side, x_max in (("left", -sch.e_rail_gap_mm / 2.0), ("right", sch.e_rail_gap_mm / 2.0 + 80.0)):
        body = _placed(
            extrude_profile("4080", sch.e_rail_length_mm),
            (x_max, -e_half_len, p.z_e_top_mm - h),
            *_ALONG_Y_4080,
        )
        # countersunk/counterbored fixing holes at both D-beam crossings
        xc = x_max - 40.0
        for yc in (-d_span, d_span):
            for dx in (-22.0, 22.0):
                for dy in (-35.0, 35.0):
                    hole = Pos(xc + dx, yc + dy, p.z_e_top_mm - 21.0) * Cylinder(3.5, 44.0)
                    cbore = Pos(xc + dx, yc + dy, p.z_e_top_mm - 2.0) * Cylinder(6.0, 6.0)
                    body = body - hole - cbore
        instances.append(
            RSInstance(f"upper-rail-E-{side}", _part_key("4080", sch.e_rail_length_mm), "upper", body)
        )

    # --- corner brackets (8 modelled of 12 supplied) ----------------------
    for idx, (bx, by, u, v) in enumerate(_bracket_placements(p)):
        if u[0] * v[1] - u[1] * v[0] < 0:
            u, v = v, u
        body = _placed(
            build_corner_bracket(p),
            (bx, by, p.z_bottom_top_mm),
            (u[0], u[1], 0.0),
            (v[0], v[1], 0.0),
            (0.0, 0.0, 1.0),
        )
        instances.append(RSInstance(f"corner-bracket-{idx + 1}", "corner-bracket", "brackets", body))
    return instances


def build_rs_platform_assembly(p: RSParams = RS) -> Compound:
    """Aluminium extrusion platform only (extrusions + corner brackets)."""
    instances = build_rs_platform_instances(p)
    children = []
    for inst in instances:
        inst.body.label = inst.name
        children.append(inst.body)
    return Compound(children=children, label="RS ULTIMATE extrusion platform")


# ---------------------------------------------------------------------------
# Complete mechanical assembly
# ---------------------------------------------------------------------------


def _puck_xy(p: RSParams = RS) -> list[tuple[float, float]]:
    hx = p.puck_spacing_x_mm / 2.0  # 376
    hy = p.puck_spacing_y_mm / 2.0  # 510
    return [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)]


def build_rs_instances(p: RSParams = RS, include_electronics: bool = False) -> list[RSInstance]:
    """Every mechanical body of the RS ULTIMATE Gen 2, fully placed."""
    instances = build_rs_platform_instances(p)
    hx = p.puck_spacing_x_mm / 2.0
    hy = p.puck_spacing_y_mm / 2.0

    # --- sliding plates (Z 40..45) ---------------------------------------
    plate = build_sliding_plate(p)
    for corner, (px, py) in zip(("front-left", "front-right", "rear-right", "rear-left"), _puck_xy(p)):
        body = plate if px < 0 else Rot(0, 0, 180) * plate
        body = body.moved(Location((px * p.plate_center_x_mm / hx, py * p.plate_center_y_mm / hy, p.z_bottom_top_mm)))
        instances.append(RSInstance(f"sliding-plate-{corner}", "sliding-plate", "slick", body))

    # --- slick tyres (Z 45..90) ------------------------------------------
    tire = build_slick_tire(p)
    for corner, (px, py) in zip(("front-left", "front-right", "rear-right", "rear-left"), _puck_xy(p)):
        body = tire.moved(Location((px, py, p.z_plate_top_mm)))
        instances.append(RSInstance(f"slick-tire-{corner}", "slick-tire", "slick", body))

    # --- suspension pucks (Z 130..200) -----------------------------------
    puck = build_suspension_puck(p)
    for corner, (px, py) in zip(("front-left", "front-right", "rear-right", "rear-left"), _puck_xy(p)):
        body = puck.moved(Location((px, py, p.z_d_top_mm)))
        instances.append(RSInstance(f"suspension-puck-{corner}", "suspension-puck", "slick", body))

    # --- Omni Pod (sits on B crossmember, local z=0 at Z 40) -------------
    instances.append(
        RSInstance(
            "omni-pod",
            "omni-pod",
            "mechanics",
            build_omni_pod(p).moved(Location((0.0, 0.0, p.z_bottom_top_mm))),
        )
    )

    # --- pivot bridge (Z 170..178, clevis ears below the front edge) -----
    instances.append(
        RSInstance(
            "pivot-bridge",
            "pivot-bridge",
            "mechanics",
            build_pivot_bridge(p).moved(Location((0.0, 0.0, p.z_e_top_mm))),
        )
    )

    # --- vertical actuators (rod foot at Z 200, motor top at 780) --------
    vertical = build_rs_actuator("knob", p)
    for corner, (px, py) in zip(("front-left", "front-right", "rear-right", "rear-left"), _puck_xy(p)):
        body = vertical.moved(Location((px, py, p.z_puck_top_mm)))
        instances.append(RSInstance(f"vertical-actuator-{corner}", "rs-actuator-vertical", "actuators", body))

    # --- traction-loss actuators (along X at Y = +/-255, Z = 82) ----------
    tl = build_rs_actuator("eye", p)
    rail_face = p.profiles.e_rail_gap_mm / 2.0  # 210
    pin_x_local = 42.0
    tl_eye_x = rail_face - pin_x_local  # 168
    # rear TL: axis +X, rod eye at the left rail; frame ex=(0,0,-1) flips local Z into +X
    rear_eye = (-tl_eye_x, p.tl_axis_y_mm, p.tl_axis_z_mm)
    rear_frame = ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))
    instances.append(
        RSInstance("tl-actuator-rear", "rs-actuator-horizontal", "actuators", _placed(tl, rear_eye, *rear_frame))
    )
    # front TL: axis -X, rod eye at the right rail
    front_eye = (tl_eye_x, -p.tl_axis_y_mm, p.tl_axis_z_mm)
    front_frame = ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0), (-1.0, 0.0, 0.0))
    instances.append(
        RSInstance("tl-actuator-front", "rs-actuator-horizontal", "actuators", _placed(tl, front_eye, *front_frame))
    )

    # rod-end clevis brackets on the E-rail inner faces
    clevis = build_tl_clevis(p)
    instances.append(
        RSInstance(
            "tl-clevis-rear",
            "tl-clevis",
            "mounts",
            clevis.moved(Location((-rail_face, p.tl_axis_y_mm, p.tl_axis_z_mm))),
        )
    )
    right_face = (( -1.0, 0.0, 0.0), (0.0, -1.0, 0.0), (0.0, 0.0, 1.0))
    instances.append(
        RSInstance(
            "tl-clevis-front",
            "tl-clevis",
            "mounts",
            _placed(clevis, (rail_face, -p.tl_axis_y_mm, p.tl_axis_z_mm), *right_face),
        )
    )

    # motor-end saddles on the C-rail tops (local z=0 on the rail top at Z 40)
    saddle = build_tl_saddle(p)
    mount_z = p.actuator_length_mm * 0.75 + 1.0  # 436: centre of the motor mount block
    instances.append(
        RSInstance(
            "tl-saddle-rear",
            "tl-saddle",
            "mounts",
            saddle.moved(Location((-tl_eye_x + mount_z, p.tl_axis_y_mm, p.z_bottom_top_mm))),
        )
    )
    instances.append(
        RSInstance(
            "tl-saddle-front",
            "tl-saddle",
            "mounts",
            saddle.moved(Location((tl_eye_x - mount_z, -p.tl_axis_y_mm, p.z_bottom_top_mm))),
        )
    )

    # --- surge actuator (along Y, X = 0, Z = 166; motor at front) ---------
    surge_eye = (0.0, p.surge_rod_end_y_mm, p.surge_axis_z_mm)
    surge_frame = ((0.0, 0.0, -1.0), (1.0, 0.0, 0.0), (0.0, -1.0, 0.0))
    instances.append(
        RSInstance("surge-actuator", "rs-actuator-horizontal", "actuators", _placed(tl, surge_eye, *surge_frame))
    )
    # motor-end riser on the front inner A beam: pivot at local (y=-8, z=126)
    riser_origin = (0.0, p.surge_rod_end_y_mm - (p.actuator_length_mm * 0.75 + 1.0) + 8.0 + 46.0, p.z_bottom_top_mm)
    instances.append(
        RSInstance("surge-riser", "surge-riser", "mounts", build_surge_riser(p).moved(Location(riser_origin)))
    )

    if include_electronics:
        instances.extend(_electronics_instances(p))
    return instances


def _electronics_instances(p: RSParams = RS) -> list[RSInstance]:
    """Display layout of the electronics behind the platform (floor, Y > 700)."""
    out: list[RSInstance] = []
    for i in range(p.driver_count):
        x = (i - (p.driver_count - 1) / 2.0) * 130.0
        body = build_servo_driver(p).moved(Location((x, 770.0, 0.0)))
        out.append(RSInstance(f"servo-driver-{i + 1}", "servo-driver", "electronics", body))
    out.append(
        RSInstance("amc-controller", "amc-controller", "electronics", build_amc_controller(p).moved(Location((0.0, 900.0, 0.0))))
    )
    out.append(
        RSInstance("power-unit", "power-unit", "electronics", build_power_unit(p).moved(Location((0.0, 1040.0, 0.0))))
    )
    return out


def _compound(instances: list[RSInstance], label: str) -> Compound:
    children = []
    for inst in instances:
        inst.body.label = inst.name
        children.append(inst.body)
    return Compound(children=children, label=label)


def build_rs_assembly(p: RSParams = RS, include_electronics: bool = False) -> Compound:
    """Complete RS ULTIMATE Gen 2 mechanical assembly as one Compound."""
    return _compound(
        build_rs_instances(p, include_electronics=include_electronics),
        "eRacing-Lab RS ULTIMATE Gen 2",
    )


def build_rs_unique_parts(p: RSParams = RS) -> dict[str, Part]:
    """Unique part designs in local frames (for per-part STEP exports)."""
    sch = p.profiles
    parts: dict[str, Part] = {}
    for spec in sch.layers:
        parts[_part_key(spec.profile, spec.length_mm)] = extrude_profile(spec.profile, spec.length_mm)
    parts.update(
        {
            "corner-bracket": build_corner_bracket(p),
            "sliding-plate": build_sliding_plate(p),
            "slick-tire": build_slick_tire(p),
            "suspension-puck": build_suspension_puck(p),
            "omni-pod": build_omni_pod(p),
            "pivot-bridge": build_pivot_bridge(p),
            "rs-actuator-vertical": build_rs_actuator("knob", p),
            "rs-actuator-horizontal": build_rs_actuator("eye", p),
            "tl-clevis": build_tl_clevis(p),
            "tl-saddle": build_tl_saddle(p),
            "surge-riser": build_surge_riser(p),
            "amc-controller": build_amc_controller(p),
            "servo-driver": build_servo_driver(p),
            "power-unit": build_power_unit(p),
        }
    )
    return parts


_MATERIALS: dict[str, str] = {
    "corner-bracket": "Aluminium corner bracket, red anodised",
    "sliding-plate": "Aluminium sliding plate, silver anodised (approx.)",
    "slick-tire": "Polymer slick tyre ring (approx.)",
    "suspension-puck": "Aluminium damper body, red anodised / elastomer (approx.)",
    "omni-pod": "Billet aluminium + carbon rods (approx.)",
    "pivot-bridge": "Aluminium plate, black anodised (approx.)",
    "rs-actuator-vertical": "RS series linear actuator, 150 mm stroke, 80 x 80 x 580 mm",
    "rs-actuator-horizontal": "RS series linear actuator, 150 mm stroke (100 mm used), 80 x 80 x 580 mm",
    "tl-clevis": "Steel/derlin rod-end clevis (approx.)",
    "tl-saddle": "Aluminium saddle bracket, black anodised (approx.)",
    "surge-riser": "Aluminium riser bracket, black anodised (approx.)",
    "amc-controller": "Thanos AMC 7-channel motion controller (blockout)",
    "servo-driver": "AASD-15A class AC servo driver (blockout)",
    "power-unit": "Power supply unit (blockout)",
}


def rs_bom(p: RSParams = RS) -> list[dict]:
    """Bill of materials for the full kit (instances + supplied-not-modelled hardware)."""
    counts: dict[str, int] = {}
    groups: dict[str, str] = {}
    for inst in build_rs_instances(p, include_electronics=True):
        key = inst.part_key
        if key == "corner-bracket":
            continue
        counts[key] = counts.get(key, 0) + 1
        groups.setdefault(key, inst.group)
    rows = []
    for key in sorted(counts):
        material = _MATERIALS.get(key)
        if material is None and key.startswith("extrusion-"):
            material = "Aluminium 6005A-T61 / 6105-T5 T-slot extrusion, black anodised"
        rows.append(
            {
                "part": key,
                "quantity": counts[key],
                "modelled": counts[key],
                "category": groups.get(key, "parts"),
                "material": material or "",
            }
        )
    rows.append(
        {
            "part": "corner-bracket",
            "quantity": p.brackets_supplied,
            "modelled": p.brackets_modelled,
            "category": "brackets",
            "material": _MATERIALS["corner-bracket"] + " (8 located from the top-view drawing, 4 supplied spare/hidden)",
        }
    )
    rows.sort(key=lambda row: (row["category"], row["part"]))
    return rows


__all__ = [
    "RSInstance",
    "build_rs_assembly",
    "build_rs_instances",
    "build_rs_platform_assembly",
    "build_rs_platform_instances",
    "build_rs_unique_parts",
    "rs_bom",
    "sled_y_ranges",
]
