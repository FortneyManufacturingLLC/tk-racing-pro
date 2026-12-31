# SPDX-License-Identifier: GPL-3.0-only
"""Geometry checks for the three unique aluminium plate designs."""
from __future__ import annotations

import pytest

from tk_racing_pro.plates import build_mount_plate, build_side_plate, build_top_plate

# name: (builder, size X/Y/Z, volume, area, face count)
PLATES = {
    "mount": (build_mount_plate, (118.9, 154.3, 6.35), 114065.7678, 39992.4007, 16),
    "side": (build_side_plate, (360.0, 160.0, 10.0), 217661.2327, 61282.3668, 47),
    "top": (build_top_plate, (600.0, 360.0, 10.0), 1924564.6027, 453688.1414, 58),
}


@pytest.mark.parametrize("name", sorted(PLATES))
def test_plate_envelope_and_mass_properties(name: str) -> None:
    builder, size, volume, area, faces = PLATES[name]
    part = builder()
    assert len(part.solids()) == 1
    assert part.is_valid
    bb = part.bounding_box()
    assert bb.min.X == pytest.approx(0.0, abs=1e-6)
    assert bb.min.Y == pytest.approx(0.0, abs=1e-6)
    assert bb.min.Z == pytest.approx(0.0, abs=1e-9)
    assert (bb.size.X, bb.size.Y, bb.size.Z) == pytest.approx(size, abs=1e-4)
    assert part.volume == pytest.approx(volume, rel=1e-5)
    assert part.area == pytest.approx(area, rel=1e-5)
    assert len(part.faces()) == faces


def test_side_plate_asymmetric_left_hand_part() -> None:
    # Left and right side plates are the same non-mirrored part, so the rounded
    # lobe (U = 40) stays on the deck-front side on both sides of the rig.
    part = build_side_plate()
    for x, y in ((20.0, 100.0), (40.0, 75.0)):
        assert part.is_inside((x, y, 5.0))
    assert not part.is_inside((20.0, 30.0, 5.0))
    assert part.is_inside((350.0, 30.0, 5.0))
