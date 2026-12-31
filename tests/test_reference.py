# SPDX-License-Identifier: GPL-3.0-only
"""1:1 verification of the build123d rig against the Fusion 360 reference.

``reference/fusion-v1.0/Sim Rig.step`` is the untouched Fusion export of the
design.  Every generated body is compared with the reference body of the same
index (volume, surface area, bounding box); tolerances are tight enough to catch
any real geometry change while absorbing the reference's 0.0001 mm CAD rounding.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from build123d import import_step

from tk_racing_pro.model import build_assembly, build_instances

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference" / "fusion-v1.0" / "Sim Rig.step"

# Side plates in the Fusion export carry a redundant edge split on the right
# edge (two collinear faces instead of one); the rebuilt plate has the clean
# 47-face topology.  Every other body must match the reference face count exactly.
SEAM_SPLIT_BODIES = {7, 8}


@pytest.fixture(scope="module")
def reference_solids():
    return import_step(REFERENCE).solids()


@pytest.fixture(scope="module")
def instances():
    return build_instances()


def test_reference_has_twelve_bodies(reference_solids) -> None:
    assert len(reference_solids) == 12


@pytest.mark.parametrize("index", range(12))
def test_body_matches_fusion_reference(index: int, reference_solids, instances) -> None:
    mine = instances[index].body
    ref = reference_solids[index]
    assert len(mine.solids()) == 1
    assert mine.is_valid

    assert mine.volume == pytest.approx(ref.volume, rel=1e-5)
    assert mine.area == pytest.approx(ref.area, rel=1e-5)

    mb, rb = mine.bounding_box(), ref.bounding_box()
    for attr in ("min", "max"):
        m, r = getattr(mb, attr), getattr(rb, attr)
        assert (m.X, m.Y, m.Z) == pytest.approx((r.X, r.Y, r.Z), abs=1e-3)

    if index not in SEAM_SPLIT_BODIES:
        assert len(mine.faces()) == len(ref.faces())


def test_assembly_matches_reference_totals(reference_solids) -> None:
    assembly = build_assembly()
    ref_volume = sum(s.volume for s in reference_solids)
    assert assembly.volume == pytest.approx(ref_volume, rel=1e-5)
    assert len(assembly.solids()) == len(reference_solids) == 12
