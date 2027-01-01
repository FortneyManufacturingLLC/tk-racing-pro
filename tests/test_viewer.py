# SPDX-License-Identifier: GPL-3.0-only
"""Checks for the interactive hardware-viewer assets and manifest."""
from __future__ import annotations

import json
import struct
from pathlib import Path

from tk_racing_pro import accessories as acc

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "viewer.json"
MODELS = ROOT / "models"

EXPECTED_NODES = {
    "rig_frame",
    "rig_crossbars",
    "rig_deck",
    "uprights",
    "wheel_mount",
    "side_arm",
    "seat_rails",
    "seat_sliders",
    "pc_shelf",
    "keyboard_tray",
    "mouse_tray",
    "cup_holder",
    "phone_holder",
    "bottom_mount_wheel_deck",
    "monitor_stand",
    "rs_bottom_assembly",
    "rs_vertical_actuators",
}
FINISHES = ("pro-black", "elite-green-yellow")


def _glb_node_names(path: Path) -> set[str]:
    blob = path.read_bytes()
    assert blob[:4] == b"glTF", f"{path} is not a binary GLB"
    chunk_length = struct.unpack_from("<I", blob, 12)[0]
    document = json.loads(blob[20 : 20 + chunk_length])
    return {node.get("name") for node in document.get("nodes", []) if node.get("name")}


def test_glbs_contain_all_nodes_for_both_finishes() -> None:
    for finish in FINISHES:
        glb = MODELS / f"tk-racing-{finish}.glb"
        assert glb.is_file(), f"missing {glb}"
        assert _glb_node_names(glb) >= EXPECTED_NODES


def test_manifest_covers_finishes_and_nodes() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["schema"] == "fortney.hardware-viewer/v1"
    controls = {c["id"]: c for c in manifest["controls"]}
    assert controls["finish"]["default"] == "pro-black"
    assert {o["value"] for o in controls["finish"]["options"]} == set(FINISHES)
    for node in EXPECTED_NODES:
        assert f"show_{node}" in controls
    layers = manifest["layers"]
    assert len(layers) == len(FINISHES) * len(EXPECTED_NODES)
    seen = set()
    for layer in layers:
        finish = layer["when"]["finish"]
        node = layer["node"]
        assert finish in FINISHES and node in EXPECTED_NODES
        assert layer["glb"] == f"models/tk-racing-{finish}.glb"
        assert layer["when"][f"show_{node}"] is True
        seen.add((finish, node))
    assert seen == {(f, n) for f in FINISHES for n in EXPECTED_NODES}


def test_presets_are_valid_control_values() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    controls = {c["id"]: c for c in manifest["controls"]}
    assert len(manifest["presets"]) >= 2
    for preset in manifest["presets"]:
        assert "show_rs_vertical_actuators" in preset["controls"]
        assert "show_rs_bottom_assembly" in preset["controls"]
        for cid, value in preset["controls"].items():
            control = controls[cid]
            if control["type"] == "select":
                assert value in {o["value"] for o in control["options"]}
            else:
                assert isinstance(value, bool)


def test_built_viewer_pages_exist() -> None:
    for rel in ("docs/index.html", "exports/tk-racing-pro-viewer.html"):
        page = ROOT / rel
        assert page.is_file() and page.stat().st_size > 1_000_000
        text = page.read_text(encoding="utf-8", errors="ignore")
        assert "TK Racing" in text
        assert "viewer" in text.lower()


def test_catalog_modelled_keys_match_builders() -> None:
    modelled = {s.key for s in acc.ACCESSORY_CATALOG if s.status == "modelled (approx)"}
    assert modelled == set(acc.build_accessories())
