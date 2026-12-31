# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Fortney Sim Rig parametric CAD."""
from .model import (
    DEFAULT_VARIANT,
    RigInstance,
    bom,
    build_assembly,
    build_instances,
    build_parts,
)
from .params import PROFILES, VARIANTS, RigParams
from .plates import build_mount_plate, build_side_plate, build_top_plate
from .profiles import (
    extrude_profile,
    profile_4040,
    profile_4080,
    profile_40120,
    section_face,
)

__all__ = [
    "DEFAULT_VARIANT",
    "PROFILES",
    "VARIANTS",
    "RigInstance",
    "RigParams",
    "bom",
    "build_assembly",
    "build_instances",
    "build_mount_plate",
    "build_parts",
    "build_side_plate",
    "build_top_plate",
    "extrude_profile",
    "profile_4040",
    "profile_4080",
    "profile_40120",
    "section_face",
]
