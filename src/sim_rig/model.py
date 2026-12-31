# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fortney Sim Rig assembly geometry.

The rig is twelve bodies: seven 40-series aluminium extrusions, five aluminium
plates (three unique designs) and nothing else.  :func:`build_assembly` returns
the full rig as one Compound in the Fusion reference frame; :func:`build_parts`
returns the six unique manufactured parts for per-part exports.

Instance order of :func:`build_assembly` matches the reference STEP bodies:

====  ===========================================================
 0    mount plate, horizontal (inside wheel deck)
 1    rail, 40120 x 1450, left
 2    crossmember, 40120 x 500, front
 3    rail, 40120 x 1450, right
 4    crossmember, 40120 x 500, rear
 5    crossmember, 40120 x 500, middle
 6    mount plate, vertical (inner face of left rail)
 7    side plate, left
 8    side plate, right
 9    top deck plate, 600 x 360 x 10
 10   4040 crossbar x 580 under wheel deck, front
 11   4040 crossbar x 580 under wheel deck, rear
====  ===========================================================
"""
from __future__ import annotations

from dataclasses import dataclass

from build123d import Compound, Location, Part
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from .params import PROFILES, VARIANTS, CrossmemberParams, RigParams
from .plates import build_mount_plate, build_side_plate, build_top_plate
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


def _label(shape: Part, name: str) -> Part:
    shape.label = name
    return shape


def _part_key(profile: str, length_mm: float) -> str:
    return f"extrusion-{profile}-{length_mm:g}"


def build_parts(params: RigParams | None = None) -> dict[str, Part]:
    """Build the six unique parts in their local frames (no placement)."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    parts: dict[str, Part] = {
        "plate-mount": build_mount_plate(),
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
    """Build every body of the rig in the reference order, fully placed."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    rail_spec = PROFILES[params.rail_profile]
    bar_spec = PROFILES[params.deck_crossbar_profile]
    rail_h = rail_spec.height_mm  # 40
    rail_w = rail_spec.width_mm  # 120
    bar_w = bar_spec.width_mm
    bar_h = bar_spec.height_mm

    instances: list[RigInstance] = []

    # 0 - horizontal mounting plate inside the deck
    inst = RigInstance(
        "mount-plate-horizontal",
        "plate-mount",
        _placed(
            build_mount_plate(),
            params.mount_plate_horizontal_min_mm,
            (1, 0, 0), (0, 1, 0), (0, 0, 1),
        ),
    )
    instances.append(inst)

    # 1 - left rail (40120 x 1450), section x(120) -> +Z, y(40) -> +X, z(len) -> +Y
    rail_frame = ((0, 0, 1), (1, 0, 0), (0, 1, 0))
    instances.append(
        RigInstance(
            "rail-left-40120",
            f"extrusion-{params.rail_profile}-{params.rail_length_mm:g}",
            _placed(
                extrude_profile(params.rail_profile, params.rail_length_mm),
                (0.0, 0.0, 0.0),
                *rail_frame,
            ),
        )
    )

    # 2 - front crossmember (40120 x 500)
    # frame: section width x(120) -> -Z, height y(40) -> +Y, length z -> +X
    cross_frame = ((0, 0, -1), (0, 1, 0), (1, 0, 0))

    def crossmember(c: CrossmemberParams) -> RigInstance:
        origin = (c.center_x_mm - c.length_mm / 2.0, c.center_y_mm - rail_h / 2.0, rail_w)
        return RigInstance(
            f"crossmember-40120-{c.center_y_mm:g}",
            f"extrusion-{params.rail_profile}-{c.length_mm:g}",
            _placed(extrude_profile(params.rail_profile, c.length_mm), origin, *cross_frame),
        )

    front, middle, rear = params.crossmembers
    instances.append(crossmember(front))

    # 3 - right rail, same frame as the left rail shifted by frame_width - 40
    instances.append(
        RigInstance(
            "rail-right-40120",
            f"extrusion-{params.rail_profile}-{params.rail_length_mm:g}",
            _placed(
                extrude_profile(params.rail_profile, params.rail_length_mm),
                (params.frame_width_mm - rail_h, 0.0, 0.0),
                *rail_frame,
            ),
        )
    )

    # 4 - rear crossmember, 5 - middle crossmember
    instances.append(crossmember(rear))
    instances.append(crossmember(middle))

    # 6 - vertical mounting plate on the inner face of the left rail
    instances.append(
        RigInstance(
            "mount-plate-vertical",
            "plate-mount",
            _placed(
                build_mount_plate(),
                params.mount_plate_vertical_min_mm,
                (0, 1, 0), (0, 0, 1), (1, 0, 0),
            ),
        )
    )

    # 7, 8 - side plates: local (length, height, thickness) -> (Y, Z, X)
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

    # 9 - top deck plate: local XY -> world XY, thickness -> +Z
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

    # 10, 11 - 4040 crossbars under the deck: local x(width) -> +Y, y(height) -> +Z, z(length) -> +X
    bar_frame = ((0, 1, 0), (0, 0, 1), (1, 0, 0))
    for i, bar in enumerate(params.deck_crossbars, start=1):
        origin = (0.0, bar.center_y_mm - bar_w / 2.0, bar.center_z_mm - bar_h / 2.0)
        instances.append(
            RigInstance(
                f"deck-crossbar-4040-{i}",
                f"extrusion-{params.deck_crossbar_profile}-{bar.length_mm:g}",
                _placed(
                    extrude_profile(params.deck_crossbar_profile, bar.length_mm),
                    origin,
                    *bar_frame,
                ),
            )
        )

    return instances


def build_assembly(params: RigParams | None = None) -> Compound:
    """Build the complete rig as one Compound of twelve located solids."""
    instances = build_instances(params)
    children = []
    for inst in instances:
        body = _label(inst.body, inst.name)
        children.append(body)
    return Compound(children=children, label="Sim Rig")


def bom(params: RigParams | None = None) -> list[dict]:
    """Return a bill of materials for the rig (one row per unique part)."""
    params = params or VARIANTS[DEFAULT_VARIANT]
    counts: dict[str, int] = {}
    for inst in build_instances(params):
        counts[inst.part_key] = counts.get(inst.part_key, 0) + 1
    material = {
        "plate-mount": "Aluminium 6061-T6, 6.35 mm plate",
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
