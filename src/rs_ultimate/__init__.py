# SPDX-License-Identifier: CERN-OHL-S-2.0
"""eRacing-Lab RS ULTIMATE Gen 2 — parametric build123d reference model.

Quick start::

    from rs_ultimate import build_assembly, build_platform_assembly, RS

    platform = build_platform_assembly()  # 11 extrusions + 8 brackets
    kit = build_assembly()                # complete mechanical assembly
    custom = RS.with_spacing(800.0, 1080.0)  # different vertical-actuator spacing
    kit_custom = build_assembly(custom)

    from rs_ultimate.chassis import CHASSIS_PRESETS, check_chassis
    report = check_chassis(CHASSIS_PRESETS["tk-racing-pro"])
"""
from .chassis import (
    CHASSIS_PRESETS,
    ChassisSpec,
    FitCheck,
    FitReport,
    build_chassis_overlay,
    build_with_chassis,
    check_all_presets,
    check_chassis,
)
from .model import (
    AssemblyInstance,
    bom,
    build_assembly,
    build_instances,
    build_platform_assembly,
    build_platform_instances,
    build_unique_parts,
    sled_y_ranges,
)
from .params import (
    ERACING_SPACING_X_RANGE_MM,
    ERACING_SPACING_Y_RANGE_MM,
    RS,
    MemberSpec,
    RSParams,
    RSProfileSchedule,
)
from .profiles import (
    PROFILES,
    ProfileSpec,
    extrude_profile,
    profile_4040,
    profile_4080,
    profile_40120,
    profile_40160,
    profile_spec,
    section_face,
)

__all__ = [
    "CHASSIS_PRESETS",
    "ERACING_SPACING_X_RANGE_MM",
    "ERACING_SPACING_Y_RANGE_MM",
    "PROFILES",
    "RS",
    "AssemblyInstance",
    "ChassisSpec",
    "FitCheck",
    "FitReport",
    "MemberSpec",
    "ProfileSpec",
    "RSParams",
    "RSProfileSchedule",
    "bom",
    "build_assembly",
    "build_chassis_overlay",
    "build_instances",
    "build_platform_assembly",
    "build_platform_instances",
    "build_unique_parts",
    "build_with_chassis",
    "check_all_presets",
    "check_chassis",
    "extrude_profile",
    "profile_4040",
    "profile_4080",
    "profile_40120",
    "profile_40160",
    "profile_spec",
    "section_face",
    "sled_y_ranges",
]
