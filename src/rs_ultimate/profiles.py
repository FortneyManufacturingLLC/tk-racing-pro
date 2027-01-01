# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Reusable 40-series T-slot extrusion builders with arbitrary cut lengths.

Four profiles are available:

* ``profile_4040(length_mm)``  - 4-slot square section, 40 mm x 40 mm
* ``profile_4080(length_mm)``  - 6-slot section, 80 mm x 40 mm
* ``profile_40120(length_mm)`` - 8-slot section, 120 mm x 40 mm
* ``profile_40160(length_mm)`` - 10-slot section, 160 mm x 40 mm

Every builder returns a ``build123d`` Part whose local frame is: cross-section
in the XY plane with its lower-left corner at the origin (X = section width,
Y = section height), extruded along +Z from ``z = 0`` to ``z = length_mm``.

The RS ULTIMATE platform uses 40120 (A sleds), 40160 (B and D crossmembers)
and 4080 (C and E rails).  4040 and 4080 are also used by the chassis-overlay
builder (:mod:`rs_ultimate.chassis`).  The 2-D sections live in
:mod:`rs_ultimate.profile_sections`.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from build123d import Edge, Face, Location, Part, Plane, Wire, extrude

from .profile_sections import SECTIONS, Loop


@dataclass(frozen=True)
class ProfileSpec:
    """Outside envelope and cross-sectional area of one T-slot profile."""

    name: str
    width_mm: float
    height_mm: float
    section_area_mm2: float


PROFILES: dict[str, ProfileSpec] = {
    "4040": ProfileSpec("4040", 40.0, 40.0, 666.033071),
    "4080": ProfileSpec("4080", 80.0, 40.0, 1262.264889),
    "40120": ProfileSpec("40120", 120.0, 40.0, 1858.385596),
    # 10-slot 40 x 160 member (4 modules), synthesised from the 4040 module.
    "40160": ProfileSpec("40160", 160.0, 40.0, 2454.819744),
}


def _wire_from_loop(loop: Loop) -> Wire:
    edges: list[Edge] = []
    for seg in loop:
        kind = seg[0]
        if kind == "L":
            edges.append(Edge.make_line((seg[1], seg[2], 0), (seg[3], seg[4], 0)))
        elif kind == "A":
            edges.append(
                Edge.make_three_point_arc(
                    (seg[1], seg[2], 0), (seg[3], seg[4], 0), (seg[5], seg[6], 0)
                )
            )
        elif kind == "C":
            edges.append(Edge.make_circle(seg[3], Plane(origin=(seg[1], seg[2], 0))))
        else:  # pragma: no cover - data guard
            raise ValueError(f"unknown section segment {kind!r}")
    return Wire(edges)


@cache
def section_face(profile: str) -> Face:
    """Return a copy of the profile's 2-D cross-section in the XY plane."""
    if profile not in SECTIONS:
        raise KeyError(f"unknown profile {profile!r}; choose from {sorted(SECTIONS)}")
    loops = SECTIONS[profile]
    face = Face(_wire_from_loop(loops[0]), [_wire_from_loop(loop) for loop in loops[1:]])
    bb = face.bounding_box()
    return face.moved(Location((-bb.min.X, -bb.min.Y, 0.0)))


def extrude_profile(profile: str, length_mm: float) -> Part:
    """Extrude the named profile to ``length_mm`` along +Z (local frame)."""
    if length_mm <= 0:
        raise ValueError(f"length_mm must be positive, got {length_mm}")
    return extrude(section_face(profile), amount=float(length_mm))


def profile_4040(length_mm: float) -> Part:
    """4040 4-slot extrusion, 40 mm square section x ``length_mm`` long."""
    return extrude_profile("4040", length_mm)


def profile_4080(length_mm: float) -> Part:
    """4080 6-slot extrusion, 80 mm x 40 mm section x ``length_mm`` long."""
    return extrude_profile("4080", length_mm)


def profile_40120(length_mm: float) -> Part:
    """40120 8-slot extrusion, 120 mm x 40 mm section x ``length_mm`` long."""
    return extrude_profile("40120", length_mm)


def profile_40160(length_mm: float) -> Part:
    """40160 10-slot extrusion, 160 mm x 40 mm section x ``length_mm`` long."""
    return extrude_profile("40160", length_mm)


def profile_spec(profile: str) -> ProfileSpec:
    """Return the :class:`ProfileSpec` for ``profile``."""
    return PROFILES[profile]


__all__ = [
    "PROFILES",
    "ProfileSpec",
    "extrude_profile",
    "profile_4040",
    "profile_4080",
    "profile_40120",
    "profile_40160",
    "profile_spec",
    "section_face",
]
