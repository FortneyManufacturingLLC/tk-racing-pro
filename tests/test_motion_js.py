# SPDX-License-Identifier: GPL-3.0-only
"""Checks for the tk-racing-pro adaptation of rs-ultimate's 6-DOF motion driver."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from rs_ultimate.attach import TK_RACING_PRO_OFFSET_MM

ROOT = Path(__file__).resolve().parents[1]
MOTION_JS = ROOT / "tools" / "motion.js"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is required to exercise tools/motion.js")


def _run(js: str):
    result = subprocess.run(
        [NODE, "-e", js],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return json.loads(result.stdout)


def _apply(m, p):
    return [
        m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
        m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
        m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
    ]


@pytest.fixture(scope="module")
def motion():
    """Evaluated motion matrices in the sim-rig glTF frame (metres, Y up)."""
    js = r"""
const M = require('./tools/motion.js');
const mat = (g, v) => { const m = M.matrix(g, v); return m ? Array.from(m) : null; };
const out = {
  rig0: mat('rig', {}),
  rigHeave: mat('rig', {heave: 75}),
  rigRoll: mat('rig', {roll: 10}),
  rigSway: mat('rig', {sway: 50}),
  upperSurge: mat('upper', {surge: 50}),
  slickFl: mat('upper_corner_fl', {spanX: 826}),
  slickFr: mat('upper_corner_fr', {spanX: 826}),
  bodyFl: mat('rig_corner_fl', {spanX: 826}),
  rodFl: mat('rod_fl', {spanX: 826}),
  unknown: mat('sidecar_frame', {}),
  ids: M.ids,
  spanIds: M.spanIds,
  limits: M.limits({spanX: 826, spanY: 1100}),
  constrained: M.constrain({heave: 500, pitch: 30, roll: 30, surge: 500, sway: 500, yaw: 90}),
};
console.log(JSON.stringify(out));
"""
    return _run(js)


def test_rs_origin_constant_matches_the_vendored_attach_offset() -> None:
    text = (ROOT / "tools" / "motion.js").read_text(encoding="utf-8")
    m = re.search(r"const RS_ORIGIN_MM = \[([^\]]+)\];", text)
    assert m, "RS_ORIGIN_MM constant missing from tools/motion.js"
    origin = [float(v) for v in m.group(1).split(",")]
    assert origin == pytest.approx([float(v) for v in TK_RACING_PRO_OFFSET_MM])
    assert origin == pytest.approx([290.0, 725.0, -300.0])


def test_neutral_pose_is_identity_and_static_groups_are_null(motion) -> None:
    assert motion["unknown"] is None
    ident = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
    for i, v in enumerate(ident):
        assert motion["rig0"][i] == pytest.approx(v, abs=1e-6)
    assert motion["ids"] == ["heave", "pitch", "roll", "surge", "sway", "yaw"]
    assert motion["spanIds"] == ["spanX", "spanY"]


def test_rig_motion_uses_the_rs_offset_origin(motion) -> None:
    # Heave is a pure vertical translation in the sim-rig glTF frame.
    assert motion["rigHeave"][12:15] == pytest.approx([0.0, 0.075, 0.0], abs=1e-6)
    # Sway +50 is a pure +X translation.
    assert motion["rigSway"][12:15] == pytest.approx([0.05, 0.0, 0.0], abs=1e-6)
    # Surge +50 moves rearward in RS terms = +0.05 m rig Y = -0.05 m glTF Z.
    assert motion["upperSurge"][12:15] == pytest.approx([0.0, 0.0, -0.05], abs=1e-6)
    # Roll about the RS foot-plane pivot at rig (290, 725, -100) -> glTF (0.290, -0.100, -0.725).
    # The pivot must stay fixed; a point 100 mm above it swings to +X for +roll.
    pivot_gltf = [0.290, -0.100, -0.725]
    assert _apply(motion["rigRoll"], pivot_gltf) == pytest.approx(pivot_gltf, abs=1e-5)
    above = [0.290, 0.0, -0.725]
    moved = _apply(motion["rigRoll"], above)
    assert moved[0] == pytest.approx(0.30736, abs=1e-4)
    assert moved[1] == pytest.approx(-0.00152, abs=1e-4)
    assert moved[2] == pytest.approx(-0.725, abs=1e-6)


def test_spacing_sliders_move_each_corner_in_opposite_directions(motion) -> None:
    # spanX 752 -> 826 widens by 74 mm: left corner moves -37 mm, right +37 mm in rig X.
    assert motion["slickFl"][12] == pytest.approx(-0.037, abs=2e-4)
    assert motion["slickFr"][12] == pytest.approx(+0.037, abs=2e-4)
    assert motion["bodyFl"][12] == pytest.approx(-0.037, abs=2e-4)
    assert motion["rodFl"][12] == pytest.approx(-0.037, abs=2e-4)


def test_limits_and_constraints_hold_against_extreme_inputs(motion) -> None:
    lim = motion["limits"]
    assert lim["pitch"]["max"] == pytest.approx(7.8)  # at spanY 1100
    assert lim["roll"]["max"] == pytest.approx(10.4)  # at spanX 826
    c = motion["constrained"]
    assert -75.0 <= c["heave"] <= 75.0
    assert -50.0 <= c["surge"] <= 50.0
    assert -50.0 <= c["sway"] <= 50.0
    assert -10.0 <= c["yaw"] <= 10.0
    assert c["spanX"] == 752.0 and c["spanY"] == 1020.0
