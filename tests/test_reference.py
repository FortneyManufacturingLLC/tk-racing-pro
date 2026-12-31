# SPDX-License-Identifier: GPL-3.0-only
"""Verification of the build123d rig against the Fusion 360 reference.

``reference/fusion-v1.0/Sim Rig.step`` is the untouched Fusion export of the
design.  Eight of the ten generated chassis bodies are compared one-for-one with
the reference body of the same index (volume, surface area, bounding box); the
tolerances catch any real geometry change while absorbing the reference's
0.0001 mm CAD rounding.

Deliberate changes from the capture:

* The two transducer mounting plates (reference bodies 0 and 6) were removed from
  the rig by request, so the chassis is ten bodies instead of twelve.
* 4040 scale correction: the two 4040 crossbars (reference bodies 10 and 11) were
  imported into Fusion at 96.731 % scale (38.6926 mm across instead of 40 mm),
  leaving a 0.654 mm gap above and below each bar.  The model uses the true
  40 x 40 mm section, so those two bars fill the 120..160 mm deck gap exactly and
  match the capture's placement (same centre and length) but not its scaled
  cross-section.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from build123d import import_step

from tk_racing_pro.model import build_assembly, build_instances
from tk_racing_pro.params import PROFILES

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference" / "fusion-v1.0" / "Sim Rig.step"

# Generated instance index -> reference STEP body index.
# Generated order: 0-4 rails/crossmembers, 5-6 side plates, 7 top plate,
# 8-9 4040 crossbars.  Reference 0 and 6 (transducer mount plates) are axed.
MATCHED = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 7, 6: 8, 7: 9}
SCALE_CORRECTED = {8: 10, 9: 11}
# Side plates in the Fusion export carry a redundant edge split on the right
# edge (two collinear faces instead of one); the rebuilt plate has the clean
# 47-face topology.  Every other matched body must match the face count exactly.
SEAM_SPLIT_INDICES = {5, 6}
CAPTURE_4040_WIDTH_MM = 38.692646


@pytest.fixture(scope="module")
def reference_solids():
    return import_step(REFERENCE).solids()


@pytest.fixture(scope="module")
def instances():
    return build_instances()


def test_reference_has_twelve_bodies(reference_solids) -> None:
    assert len(reference_solids) == 12


@pytest.mark.parametrize("index", sorted(MATCHED))
def test_body_matches_fusion_reference(index: int, reference_solids, instances) -> None:
    mine = instances[index].body
    ref = reference_solids[MATCHED[index]]
    assert len(mine.solids()) == 1
    assert mine.is_valid

    assert mine.volume == pytest.approx(ref.volume, rel=1e-5)
    assert mine.area == pytest.approx(ref.area, rel=1e-5)

    mb, rb = mine.bounding_box(), ref.bounding_box()
    for attr in ("min", "max"):
        m, r = getattr(mb, attr), getattr(rb, attr)
        assert (m.X, m.Y, m.Z) == pytest.approx((r.X, r.Y, r.Z), abs=1e-3)

    if index not in SEAM_SPLIT_INDICES:
        assert len(mine.faces()) == len(ref.faces())


def test_removed_transducer_mount_plates_are_not_in_the_chassis(instances) -> None:
    keys = [inst.part_key for inst in instances]
    assert "plate-mount" not in keys
    assert len(instances) == 10


@pytest.mark.parametrize("index", sorted(SCALE_CORRECTED))
def test_4040_crossbars_use_corrected_true_40mm_section(
    index: int, reference_solids, instances
) -> None:
    mine = instances[index].body
    ref = reference_solids[SCALE_CORRECTED[index]]
    assert len(mine.solids()) == 1
    assert mine.is_valid

    width, height = PROFILES["4040"].width_mm, PROFILES["4040"].height_mm
    assert (width, height) == (40.0, 40.0)
    assert mine.volume == pytest.approx(PROFILES["4040"].section_area_mm2 * 580.0, rel=1e-5)

    mb, rb = mine.bounding_box(), ref.bounding_box()
    assert (mb.size.X, mb.size.Y, mb.size.Z) == pytest.approx((580.0, 40.0, 40.0), abs=1e-4)
    assert mb.min.X == pytest.approx(rb.min.X, abs=1e-3)
    assert mb.max.X == pytest.approx(rb.max.X, abs=1e-3)
    assert (mb.min.Y + mb.max.Y) / 2 == pytest.approx((rb.min.Y + rb.max.Y) / 2, abs=1e-3)
    assert (mb.min.Z + mb.max.Z) / 2 == pytest.approx((rb.min.Z + rb.max.Z) / 2, abs=1e-3)
    assert rb.size.Y == pytest.approx(CAPTURE_4040_WIDTH_MM, abs=1e-3)
    assert mb.min.Z == pytest.approx(120.0, abs=1e-3)
    assert mb.max.Z == pytest.approx(160.0, abs=1e-3)


def test_assembly_matches_expected_volume(reference_solids, instances) -> None:
    assembly = build_assembly()
    assert len(assembly.solids()) == 10
    matched_ref_volume = sum(reference_solids[i].volume for i in MATCHED.values())
    crossbar_volume = sum(instances[i].body.volume for i in SCALE_CORRECTED)
    expected = matched_ref_volume + crossbar_volume
    assert assembly.volume == pytest.approx(expected, rel=1e-6)
    assert len(reference_solids) == 12  # untouched capture still has the two mount plates
