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

RIG_NODES = (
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
)
CORNERS = ("fl", "fr", "rr", "rl")
#: RS sidebar layers -> GLB nodes (mirrors rs-ultimate @ 7986ca1, minus electronics/chassis overlay)
RS_LAYER_NODES = {
    "bottom_frame": ("bottom_frame",),
    "upper_frame": ("upper_frame",),
    "corner_brackets": ("corner_brackets",),
    "sliding_plates": ("sliding_plates",),
    "slick_tires": tuple(f"slick_tire_{k}" for k in CORNERS),
    "suspension_pucks": tuple(f"suspension_puck_{k}" for k in CORNERS),
    "omni_pod": ("omni_pod",),
    "pivot_bridge": ("pivot_bridge",),
    "vertical_actuator_bodies": tuple(f"vertical_actuator_body_{k}" for k in CORNERS),
    "vertical_actuator_rods": tuple(f"vertical_actuator_rod_{k}" for k in CORNERS),
    "tl_actuator_rear_body": ("tl_actuator_rear_body",),
    "tl_actuator_rear_rod": ("tl_actuator_rear_rod",),
    "tl_actuator_front_body": ("tl_actuator_front_body",),
    "tl_actuator_front_rod": ("tl_actuator_front_rod",),
    "surge_actuator_body": ("surge_actuator_body",),
    "surge_actuator_rod": ("surge_actuator_rod",),
    "actuator_upper_mounts": ("actuator_upper_mounts",),
    "actuator_lower_mounts": ("actuator_lower_mounts",),
}
RS_NODES = {n for nodes in RS_LAYER_NODES.values() for n in nodes}
RS_CATEGORY = {n: cat for cat, nodes in RS_LAYER_NODES.items() for n in nodes}
RS_MOTION = {
    "upper_frame": "upper",
    "actuator_upper_mounts": "upper",
    "omni_pod": "centre",
    "pivot_bridge": "centre",
    "tl_actuator_rear_body": "tl_rear_body",
    "tl_actuator_rear_rod": "tl_rear_rod",
    "tl_actuator_front_body": "tl_front_body",
    "tl_actuator_front_rod": "tl_front_rod",
    "surge_actuator_body": "surge_body",
    "surge_actuator_rod": "surge_rod",
}
for _k in CORNERS:
    RS_MOTION[f"slick_tire_{_k}"] = f"upper_corner_{_k}"
    RS_MOTION[f"suspension_puck_{_k}"] = f"upper_corner_{_k}"
    RS_MOTION[f"vertical_actuator_body_{_k}"] = f"rig_corner_{_k}"
    RS_MOTION[f"vertical_actuator_rod_{_k}"] = f"rod_{_k}"
RS_STATIC = {
    "bottom_frame", "corner_brackets", "sliding_plates", "actuator_lower_mounts",
}
EXPECTED_NODES = set(RIG_NODES) | RS_NODES
FINISHES = ("pro-black", "elite-green-yellow")


def _glb_node_names(path: Path) -> set[str]:
    blob = path.read_bytes()
    assert blob[:4] == b"glTF", f"{path} is not a binary GLB"
    chunk_length = struct.unpack_from("<I", blob, 12)[0]
    document = json.loads(blob[20 : 20 + chunk_length])
    return {node.get("name") for node in document.get("nodes", []) if node.get("name")}


def test_glbs_contain_all_nodes_for_both_finishes() -> None:
    assert len(RIG_NODES) == 15 and len(RS_NODES) == 30 and len(EXPECTED_NODES) == 45
    for finish in FINISHES:
        glb = MODELS / f"tk-racing-{finish}.glb"
        assert glb.is_file(), f"missing {glb}"
        assert _glb_node_names(glb) >= EXPECTED_NODES


def test_manifest_covers_finishes_nodes_and_motion_groups() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["schema"] == "fortney.hardware-viewer/v1"
    controls = {c["id"]: c for c in manifest["controls"]}
    assert controls["finish"]["default"] == "pro-black"
    assert {o["value"] for o in controls["finish"]["options"]} == set(FINISHES)
    expected_controls = {"finish"} | {f"show_{n}" for n in RIG_NODES} | {
        f"show_rs_{cat}" for cat in RS_LAYER_NODES
    }
    assert set(controls) == expected_controls
    layers = manifest["layers"]
    assert len(layers) == len(FINISHES) * len(EXPECTED_NODES)
    seen = set()
    for layer in layers:
        finish = layer["when"]["finish"]
        node = layer["node"]
        assert finish in FINISHES and node in EXPECTED_NODES
        assert layer["glb"] == f"models/tk-racing-{finish}.glb"
        if node in RIG_NODES:
            assert layer["when"] == {"finish": finish, f"show_{node}": True}
            assert layer["motion"] == "rig"
        else:
            cat = RS_CATEGORY[node]
            assert layer["when"] == {"finish": finish, f"show_rs_{cat}": True}
            if node in RS_STATIC:
                assert "motion" not in layer
            else:
                assert layer["motion"] == RS_MOTION[node]
        seen.add((finish, node))
    assert seen == {(f, n) for f in FINISHES for n in EXPECTED_NODES}
    assert RS_STATIC | set(RS_MOTION) == RS_NODES


def test_motion_wiring() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    motion = manifest["motion"]
    assert motion["script"] == "tools/motion.js"
    assert (ROOT / motion["script"]).is_file()
    sliders = {s["id"]: s for s in motion["sliders"]}
    assert list(sliders) == ["heave", "pitch", "roll", "surge", "sway", "yaw", "spanX", "spanY"]
    assert sliders["heave"]["min"] == -75.0 and sliders["heave"]["max"] == 75.0
    assert sliders["pitch"]["max"] == 8.4
    assert sliders["roll"]["max"] == 12.55  # static range covers narrow spacing; driver narrows live
    assert sliders["yaw"]["max"] == 10.0
    assert (sliders["spanX"]["min"], sliders["spanX"]["max"]) == (684.0, 826.0)
    assert (sliders["spanY"]["min"], sliders["spanY"]["max"]) == (1020.0, 1100.0)
    assert sliders["spanX"]["keep"] is True and sliders["spanY"]["keep"] is True
    presets = {p["id"]: p for p in manifest["presets"]}
    all_controls = (
        {"finish"}
        | {f"show_{n}" for n in RIG_NODES}
        | {f"show_rs_{c}" for c in RS_LAYER_NODES}
    )
    for pid, val in (
        ("motion-lean-back", {"pitch": 8.4, "roll": 0.0}),
        ("motion-heave-up", {"heave": 75.0}),
        ("motion-yaw-right", {"yaw": 10.0}),
        ("spacing-wide", {"spanX": 826.0, "spanY": 1100.0}),
        ("spacing-narrow", {"spanX": 684.0, "spanY": 1020.0}),
    ):
        assert presets[pid]["motion"] == val
        assert set(presets[pid]["controls"]) == all_controls


def test_presets_are_valid_control_values() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    controls = {c["id"]: c for c in manifest["controls"]}
    assert len(manifest["presets"]) >= 4
    for preset in manifest["presets"]:
        assert set(preset["controls"]) == set(controls)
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
        assert "FORTNEY_VIEWER_MOTION" in text


def test_catalog_modelled_keys_match_builders() -> None:
    modelled = {s.key for s in acc.ACCESSORY_CATALOG if s.status == "modelled (approx)"}
    assert modelled == set(acc.build_accessories())
