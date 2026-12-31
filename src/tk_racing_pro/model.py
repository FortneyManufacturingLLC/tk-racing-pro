# SPDX-License-Identifier: CERN-OHL-S-2.0
"""TK Racing Pro assembly geometry.

The chassis is ten bodies: seven 40-series aluminium extrusions and three aluminium
plates (two unique designs: the side plate x2 and the deck top plate).  The two
transducer mounting plates from the early Fusion draft are intentionally not part
of the rig.  :func:`build_assembly` returns the full chassis as one Compound in the
Fusion reference frame; :func:`build_parts` returns the five unique manufactured
parts for per-part exports.

Instance order of :func:`build_instances` (the reference STEP body index each one
corresponds to is in brackets):

====  ===========================================================
 0    rail, 40120 x 1450, left            [ref 1]
 1    crossmember, 40120 x 500, front     [ref 2]
 2    rail, 40120 x 1450, right           [ref 3]
 3    crossmember, 40120 x 500, rear      [ref 4]
 4    crossmember, 40120 x 500, middle    [ref 5]
 5    side plate, left                    [ref 7]
 6    side plate, right                   [ref 8]
 7    top deck plate, 600 x 360 x 10      [ref 9]
 8    4040 crossbar x 580, deck front     [ref 10, 4040 scale corrected]
 9    4040 crossbar x 580, deck rear      [ref 11, 4040 scale corrected]
====  ===========================================================
"""
from __future__ import annotations

from dataclasses import dataclass

from build123d import Compound, Location, Part
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from .params import PROFILES, VARIANTS, CrossmemberParams, RigParams
from .plates import build_side_plate, build_top_plate
from .profiles import extrude_profile

DEFAULT_VARIANT = "standard"


@dataclass(frozen=True)
class RigInstance:
    """One placed solid in the rig assembly."""

    name: str
    part_key: str
    body: Part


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


def build_parts(params: RigParams | None = None) -> dict[str, Part]:
    """Build the unique chassis parts in their local frames (no placement)."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    parts: dict[str, Part] = {
        "plate-side": build_side_plate(),
        "plate-top": build_top_plate(),
    }
    rail_lengths = {params.rail_length_mm} | {c.length_mm for c in params.crossmembers}
    for length in sorted(rail_lengths):
        parts[_part_key(params.rail_profile, length)] = extrude_profile(
            params.rail_profile, length
        )
    for length in sorted({b.length_mm for b in params.deck_crossbars}):
        parts[_part_key(params.deck_crossbar_profile, length)] = extrude_profile(
            params.deck_crossbar_profile, length
        )
    return parts


def build_instances(params: RigParams | None = None) -> list[RigInstance]:
    """Build every chassis body fully placed, in the order documented above."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    rail_spec = PROFILES[params.rail_profile]
    bar_spec = PROFILES[params.deck_crossbar_profile]
    rail_h = rail_spec.height_mm  # 40
    rail_w = rail_spec.width_mm  # 120
    bar_w = bar_spec.width_mm
    bar_h = bar_spec.height_mm

    instances: list[RigInstance] = []

    # 0 - left rail: section x(120) -> +Z, y(40) -> +X, z(len) -> +Y
    rail_frame = ((0, 0, 1), (1, 0, 0), (0, 1, 0))
    instances.append(
        RigInstance(
            "rail-left-40120",
            _part_key(params.rail_profile, params.rail_length_mm),
            _placed(
                extrude_profile(params.rail_profile, params.rail_length_mm),
                (0.0, 0.0, 0.0),
                *rail_frame,
            ),
        )
    )

    # crossmembers: section width x(120) -> -Z, height y(40) -> +Y, length z -> +X
    cross_frame = ((0, 0, -1), (0, 1, 0), (1, 0, 0))

    def crossmember(c: CrossmemberParams) -> RigInstance:
        origin = (c.center_x_mm - c.length_mm / 2.0, c.center_y_mm - rail_h / 2.0, rail_w)
        return RigInstance(
            f"crossmember-40120-{c.center_y_mm:g}",
            _part_key(params.rail_profile, c.length_mm),
            _placed(extrude_profile(params.rail_profile, c.length_mm), origin, *cross_frame),
        )

    front, middle, rear = params.crossmembers
    # 1 - front crossmember
    instances.append(crossmember(front))
    # 2 - right rail
    instances.append(
        RigInstance(
            "rail-right-40120",
            _part_key(params.rail_profile, params.rail_length_mm),
            _placed(
                extrude_profile(params.rail_profile, params.rail_length_mm),
                (params.frame_width_mm - rail_h, 0.0, 0.0),
                *rail_frame,
            ),
        )
    )
    # 3 - rear crossmember, 4 - middle crossmember
    instances.append(crossmember(rear))
    instances.append(crossmember(middle))

    # 5, 6 - side plates: local (length, height, thickness) -> (Y, Z, X)
    side_frame = ((0, 1, 0), (0, 0, 1), (1, 0, 0))
    for name, x0 in (
        ("side-plate-left", -params.deck_side_thickness_mm),
        ("side-plate-right", params.frame_width_mm),
    ):
        instances.append(
            RigInstance(
                name,
                "plate-side",
                _placed(
                    build_side_plate(),
                    (x0, params.deck_y0_mm, 0.0),
                    *side_frame,
                ),
            )
        )

    # 7 - top deck plate: local XY -> world XY, thickness -> +Z
    instances.append(
        RigInstance(
            "deck-top-plate",
            "plate-top",
            _placed(
                build_top_plate(),
                (-params.deck_side_thickness_mm, params.deck_y0_mm, params.deck_shoulder_height_mm),
                (1, 0, 0), (0, 1, 0), (0, 0, 1),
            ),
        )
    )

    # 8, 9 - 4040 crossbars under the deck: x(width) -> +Y, y(height) -> +Z, z(length) -> +X
    bar_frame = ((0, 1, 0), (0, 0, 1), (1, 0, 0))
    for i, bar in enumerate(params.deck_crossbars, start=1):
        origin = (0.0, bar.center_y_mm - bar_w / 2.0, bar.center_z_mm - bar_h / 2.0)
        instances.append(
            RigInstance(
                f"deck-crossbar-4040-{i}",
                _part_key(params.deck_crossbar_profile, bar.length_mm),
                _placed(
                    extrude_profile(params.deck_crossbar_profile, bar.length_mm),
                    origin,
                    *bar_frame,
                ),
            )
        )

    return instances


def build_assembly(params: RigParams | None = None) -> Compound:
    """Build the complete chassis as one Compound of ten located solids."""
    instances = build_instances(params)
    children = [inst.body for inst in instances]
    for child, inst in zip(children, instances):
        child.label = inst.name
    return Compound(children=children, label="TK Racing Pro chassis")


def bom(params: RigParams | None = None) -> list[dict]:
    """Return a bill of materials for the chassis (one row per unique part)."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    counts: dict[str, int] = {}
    for inst in build_instances(params):
        counts[inst.part_key] = counts.get(inst.part_key, 0) + 1
    material = {
        "plate-side": "Aluminium 6061-T6, 10 mm plate",
        "plate-top": "Aluminium 6061-T6, 10 mm plate",
    }
    rows = []
    for key in sorted(counts):
        rows.append(
            {
                "part": key,
                "quantity": counts[key],
                "material": material.get(key, "Aluminium 6005A-T61 / 6105-T5 T-slot extrusion"),
            }
        )
    return rows


__all__ = [
    "DEFAULT_VARIANT",
    "RigInstance",
    "bom",
    "build_assembly",
    "build_instances",
    "build_parts",
]
