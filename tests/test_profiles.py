# SPDX-License-Identifier: GPL-3.0-only
"""Geometry checks for the reusable 4040 / 4080 / 40120 profile builders."""
from __future__ import annotations

import pytest

from tk_racing_pro.params import PROFILES
from tk_racing_pro.profiles import (
    extrude_profile,
    profile_4040,
    profile_4080,
    profile_40120,
    section_face,
)

# profile: (width, height, section area, side face count of an extrusion)
EXPECTED = {
    "4040": (38.692646, 38.692646, 617.899430, 161),
    "4080": (80.0, 40.0, 1262.264889, 222),
    "40120": (120.0, 40.0, 1858.385596, 307),
}


@pytest.mark.parametrize("profile", sorted(EXPECTED))
def test_section_matches_catalogue(profile: str) -> None:
    width, height, area, _ = EXPECTED[profile]
    face = section_face(profile)
    assert face.is_valid
    assert face.area == pytest.approx(area, rel=1e-6)
    bb = face.bounding_box()
    assert bb.min.X == pytest.approx(0.0, abs=1e-6)
    assert bb.min.Y == pytest.approx(0.0, abs=1e-6)
    assert bb.size.X == pytest.approx(width, abs=1e-6)
    assert bb.size.Y == pytest.approx(height, abs=1e-6)
    assert PROFILES[profile].section_area_mm2 == pytest.approx(area, rel=1e-6)


@pytest.mark.parametrize("profile", sorted(EXPECTED))
@pytest.mark.parametrize("length", [1.0, 137.5, 1450.0])
def test_extrusion_has_custom_length(profile: str, length: float) -> None:
    width, height, area, faces = EXPECTED[profile]
    part = extrude_profile(profile, length)
    assert len(part.solids()) == 1
    assert part.is_valid
    bb = part.bounding_box()
    assert bb.min.X == pytest.approx(0.0, abs=1e-6)
    assert bb.min.Y == pytest.approx(0.0, abs=1e-6)
    assert bb.min.Z == pytest.approx(0.0, abs=1e-9)
    assert bb.size.X == pytest.approx(width, abs=1e-6)
    assert bb.size.Y == pytest.approx(height, abs=1e-6)
    assert bb.size.Z == pytest.approx(length, abs=1e-6)
    assert part.volume == pytest.approx(area * length, rel=1e-6)
    assert len(part.faces()) == faces


def test_convenience_builders_use_the_right_sections() -> None:
    assert profile_4040(580.0).volume == pytest.approx(617.899430 * 580.0, rel=1e-6)
    assert profile_4080(100.0).volume == pytest.approx(1262.264889 * 100.0, rel=1e-6)
    assert profile_40120(1450.0).volume == pytest.approx(1858.385596 * 1450.0, rel=1e-6)


def test_validates_arguments() -> None:
    with pytest.raises(ValueError):
        extrude_profile("4040", 0.0)
    with pytest.raises(ValueError):
        extrude_profile("4040", -10.0)
    with pytest.raises(KeyError):
        extrude_profile("3030", 100.0)
