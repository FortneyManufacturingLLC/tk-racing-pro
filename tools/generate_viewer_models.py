# SPDX-License-Identifier: GPL-3.0-only
"""Generate the GLB assets for the shared FortneyMFG hardware viewer.

The viewer engine lives in https://github.com/FortneyManufacturingLLC/hardware-viewer;
this repository supplies ``viewer.json``, the GLB models under ``models/`` and the
built self-contained page under ``docs/index.html``.

Run from the repository root::

    uv run python tools/generate_viewer_models.py

Two GLBs are written, one per colourway, each containing the same world-placed
nodes: ``rig_frame``, ``rig_crossbars``, ``rig_deck`` plus the
modelled accessories ``wheel_mount``, ``bottom_mount_wheel_deck``,
``keyboard_tray``, ``mouse_tray``, ``cup_holder``, ``phone_holder``,
``seat_rails``, ``seat_sliders``, ``monitor_stand`` and the vendored
eRacing-Lab RS ULTIMATE Gen 2 motion kit mounted underneath, split into the
same 32 motion-grouped nodes as the standalone ``rs-ultimate`` viewer (upper
frame, per-corner slick rings / pucks / vertical actuator bodies / rods,
Slick Pod + pivot bridge, the two TL + one Surge actuators as separate bodies
and rods, and their mounts).  ``viewer.json`` maps those nodes to the 6-DOF
motion groups defined in ``tools/motion.js``; the whole rig rides on the RS
"rig" group.  Accessory placement is a display mock-up; see
``docs/PRODUCT_RESEARCH.md`` for the real product dimensions.
"""
from __future__ import annotations

import argparse
import struct
import tempfile
from pathlib import Path

import numpy as np
from build123d import Box, Compound, Location, Part, export_stl
from pygltflib import (
    GLTF2,
    Accessor,
    Asset,
    Attributes,
    Buffer,
    BufferView,
    Material,
    Mesh,
    Node,
    PbrMetallicRoughness,
    Primitive,
    Scene,
)

from rs_ultimate.attach import TK_RACING_PRO_OFFSET_MM
from rs_ultimate.model import build_instances as build_rs_instances
from rs_ultimate.params import RS
from tk_racing_pro.accessories import (
    build_bottom_mount_wheel_deck,
    build_cup_holder,
    build_keyboard_tray,
    build_monitor_stand,
    build_mouse_tray,
    build_pc_shelf,
    build_phone_holder,
    build_seat_pull_handle,
    build_seat_rails,
    build_seat_sliders,
    build_side_arm,
    build_uprights,
    build_wheel_mount_plate,
)
from tk_racing_pro.model import build_instances
from tk_racing_pro.params import VARIANTS

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

#: RS ULTIMATE corner suffix -> short viewer key.
CORNER_KEYS: dict[str, str] = {
    "front-left": "fl",
    "front-right": "fr",
    "rear-right": "rr",
    "rear-left": "rl",
}

#: RS ULTIMATE sidebar categories -> GLB node names (mirrors rs-ultimate @ 7986ca1).
RS_LAYER_NODES: dict[str, tuple[str, ...]] = {
    "bottom_frame": ("bottom_frame",),
    "upper_frame": ("upper_frame",),
    "corner_brackets": ("corner_brackets",),
    "sliding_plates": ("sliding_plates",),
    "slick_tires": tuple(f"slick_tire_{k}" for k in CORNER_KEYS.values()),
    "suspension_pucks": tuple(f"suspension_puck_{k}" for k in CORNER_KEYS.values()),
    "omni_pod": ("omni_pod",),
    "pivot_bridge": ("pivot_bridge",),
    "vertical_actuator_bodies": tuple(f"vertical_actuator_body_{k}" for k in CORNER_KEYS.values()),
    "vertical_actuator_rods": tuple(f"vertical_actuator_rod_{k}" for k in CORNER_KEYS.values()),
    "tl_actuator_rear_body": ("tl_actuator_rear_body",),
    "tl_actuator_rear_rod": ("tl_actuator_rear_rod",),
    "tl_actuator_front_body": ("tl_actuator_front_body",),
    "tl_actuator_front_rod": ("tl_actuator_front_rod",),
    "surge_actuator_body": ("surge_actuator_body",),
    "surge_actuator_rod": ("surge_actuator_rod",),
    "actuator_upper_mounts": ("actuator_upper_mounts",),
    "actuator_lower_mounts": ("actuator_lower_mounts",),
}
RS_NODE_ORDER = tuple(n for nodes in RS_LAYER_NODES.values() for n in nodes)

RS_PART_TO_NODE: dict[str, str] = {
    "extrusion-40120-1100": "bottom_frame",
    "extrusion-40160-500": "bottom_frame",
    "extrusion-4080-830": "bottom_frame",
    "extrusion-40160-930": "upper_frame",
    "extrusion-4080-1220": "upper_frame",
    "corner-bracket": "corner_brackets",
    "sliding-plate": "sliding_plates",
    "omni-pod": "omni_pod",
    "pivot-bridge": "pivot_bridge",
    "amc-controller": "electronics",
    "servo-driver": "electronics",
    "power-unit": "electronics",
}


def _rs_viewer_node(inst) -> str:
    """GLB node for one RS assembly instance (same split as rs-ultimate)."""
    name = inst.name
    key = inst.part_key
    if key == "slick-tire":
        return f"slick_tire_{CORNER_KEYS[name.removeprefix('slick-tire-')]}"
    if key == "suspension-puck":
        return f"suspension_puck_{CORNER_KEYS[name.removeprefix('suspension-puck-')]}"
    if name.startswith("vertical-actuator-"):
        if name.endswith("-body"):
            corner = name[len("vertical-actuator-"):-len("-body")]
            return f"vertical_actuator_body_{CORNER_KEYS[corner]}"
        corner = name[len("vertical-actuator-"):-len("-rod")]
        return f"vertical_actuator_rod_{CORNER_KEYS[corner]}"
    if name.startswith("tl-actuator-rear-"):
        return "tl_actuator_rear_body" if name.endswith("-body") else "tl_actuator_rear_rod"
    if name.startswith("tl-actuator-front-"):
        return "tl_actuator_front_body" if name.endswith("-body") else "tl_actuator_front_rod"
    if name.startswith("surge-actuator-"):
        return "surge_actuator_body" if name.endswith("-body") else "surge_actuator_rod"
    if key in ("tl-clevis", "surge-clevis"):
        return "actuator_upper_mounts"
    if key in ("tl-saddle", "surge-riser"):
        return "actuator_lower_mounts"
    return RS_PART_TO_NODE[key]


# Rig node order as written to each GLB.
RIG_NODE_ORDER = (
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
#: Node order as written to each GLB.
NODE_ORDER = RIG_NODE_ORDER + RS_NODE_ORDER

# finish -> node -> (material name, linear RGB, metallic, roughness)
MATERIALS: dict[str, dict[str, tuple[str, tuple[float, float, float], float, float]]] = {
    "pro-black": {
        "rig_frame": ("frame_black_anodized", (0.045, 0.048, 0.053), 0.78, 0.42),
        "rig_crossbars": ("crossbar_black", (0.068, 0.072, 0.078), 0.78, 0.42),
        "rig_deck": ("deck_black", (0.030, 0.032, 0.037), 0.75, 0.40),
        "uprights": ("uprights_black", (0.045, 0.048, 0.053), 0.78, 0.42),
        "wheel_mount": ("wheel_mount_steel", (0.13, 0.14, 0.16), 0.65, 0.44),
        "side_arm": ("side_arm_black", (0.050, 0.053, 0.058), 0.78, 0.42),
        "seat_rails": ("seat_rails_black", (0.060, 0.063, 0.068), 0.70, 0.42),
        "seat_sliders": ("seat_slider_steel", (0.040, 0.042, 0.046), 0.60, 0.45),
        "pc_shelf": ("pc_shelf_black", (0.034, 0.036, 0.041), 0.75, 0.40),
        "bottom_mount_wheel_deck": ("deck_accessory_black", (0.055, 0.058, 0.064), 0.72, 0.42),
        "keyboard_tray": ("tray_black", (0.060, 0.063, 0.069), 0.55, 0.45),
        "mouse_tray": ("mouse_tray_black", (0.066, 0.069, 0.075), 0.55, 0.45),
        "cup_holder": ("cup_holder_black", (0.040, 0.042, 0.047), 0.62, 0.40),
        "phone_holder": ("phone_holder_black", (0.050, 0.052, 0.057), 0.60, 0.42),
        "monitor_stand": ("monitor_stand_black", (0.045, 0.048, 0.053), 0.78, 0.42),
    },
    "elite-green-yellow": {
        "rig_frame": ("frame_green_anodized", (0.030, 0.235, 0.095), 0.72, 0.40),
        "rig_crossbars": ("crossbar_green", (0.045, 0.27, 0.11), 0.72, 0.40),
        "rig_deck": ("deck_green", (0.026, 0.21, 0.085), 0.72, 0.40),
        "uprights": ("uprights_green", (0.030, 0.235, 0.095), 0.72, 0.40),
        "wheel_mount": ("wheel_mount_green", (0.038, 0.24, 0.095), 0.68, 0.42),
        "side_arm": ("side_arm_green", (0.032, 0.24, 0.095), 0.72, 0.40),
        "seat_rails": ("seat_rails_green", (0.040, 0.25, 0.10), 0.70, 0.42),
        "seat_sliders": ("seat_slider_black_steel", (0.040, 0.042, 0.046), 0.60, 0.45),
        "pc_shelf": ("pc_shelf_green", (0.026, 0.21, 0.085), 0.72, 0.40),
        "bottom_mount_wheel_deck": ("deck_accessory_green", (0.040, 0.24, 0.095), 0.68, 0.42),
        "keyboard_tray": ("tray_yellow_gold", (0.86, 0.62, 0.055), 0.55, 0.40),
        "mouse_tray": ("mouse_tray_yellow_gold", (0.86, 0.62, 0.055), 0.55, 0.40),
        "cup_holder": ("cup_holder_black", (0.040, 0.042, 0.047), 0.62, 0.40),
        "phone_holder": ("phone_holder_green", (0.035, 0.235, 0.095), 0.65, 0.42),
        "monitor_stand": ("monitor_stand_green", (0.035, 0.235, 0.095), 0.72, 0.42),
    },
}

# RS ULTIMATE finish: red on black (mirrors rs-ultimate @ 7986ca1).
_RS_MATERIALS: dict[str, tuple[str, tuple[float, float, float], float, float]] = {
    "bottom_frame": ("frame_black_anodized", (0.040, 0.042, 0.047), 0.78, 0.42),
    "upper_frame": ("upper_black_anodized", (0.048, 0.050, 0.056), 0.78, 0.42),
    "corner_brackets": ("bracket_red_anodized", (0.72, 0.075, 0.055), 0.72, 0.38),
    "sliding_plates": ("plate_silver_anodized", (0.62, 0.64, 0.67), 0.80, 0.34),
    "slick_tires": ("slick_tire_polymer", (0.018, 0.018, 0.020), 0.05, 0.72),
    "suspension_pucks": ("puck_red_anodized", (0.68, 0.075, 0.060), 0.70, 0.36),
    "omni_pod": ("omni_pod_red", (0.42, 0.060, 0.050), 0.62, 0.40),
    "pivot_bridge": ("bridge_black", (0.040, 0.042, 0.047), 0.75, 0.42),
    "vertical_actuator_bodies": ("actuator_red_black", (0.26, 0.045, 0.040), 0.62, 0.40),
    "vertical_actuator_rods": ("actuator_rod_steel", (0.58, 0.60, 0.64), 0.86, 0.28),
    "tl_actuator_rear_body": ("actuator_red_black", (0.26, 0.045, 0.040), 0.62, 0.40),
    "tl_actuator_rear_rod": ("actuator_rod_steel", (0.58, 0.60, 0.64), 0.86, 0.28),
    "tl_actuator_front_body": ("actuator_red_black", (0.26, 0.045, 0.040), 0.62, 0.40),
    "tl_actuator_front_rod": ("actuator_rod_steel", (0.58, 0.60, 0.64), 0.86, 0.28),
    "surge_actuator_body": ("actuator_red_black", (0.26, 0.045, 0.040), 0.62, 0.40),
    "surge_actuator_rod": ("actuator_rod_steel", (0.58, 0.60, 0.64), 0.86, 0.28),
    "actuator_upper_mounts": ("mounts_black", (0.045, 0.047, 0.052), 0.70, 0.42),
    "actuator_lower_mounts": ("mounts_black", (0.045, 0.047, 0.052), 0.70, 0.42),
}
for _materials in MATERIALS.values():
    for _layer, _nodes in RS_LAYER_NODES.items():
        for _node in _nodes:
            _materials[_node] = _RS_MATERIALS[_layer]


def _frame(shape, origin, ex, ey, ez):
    """Return ``shape`` placed in the rigid frame (origin, ex, ey, ez)."""
    from OCP.gp import gp_Trsf
    from OCP.TopLoc import TopLoc_Location

    trsf = gp_Trsf()
    trsf.SetValues(
        ex[0], ey[0], ez[0], origin[0],
        ex[1], ey[1], ez[1], origin[1],
        ex[2], ey[2], ez[2], origin[2],
    )
    return shape.moved(Location(TopLoc_Location(trsf)))


def _node_shapes() -> dict[str, list[Part]]:
    """World-placed shapes for every viewer node (rig frame: X across, Y to rear, Z up)."""
    instances = build_instances(VARIANTS["standard"])
    bodies = [inst.body for inst in instances]

    wheel_plate = _frame(
        build_wheel_mount_plate(),
        (290.0, 680.0, 580.0),
        (1, 0, 0), (0, 0, 1), (0, -1, 0),
    )
    # two side brackets joining the plate (Y ~ 680..750) to the uprights (front face Y = 800)
    brackets = [Box(12.0, 116.0, 105.0).translate((x, 742.0, 622.0)) for x in (0.0, 580.0)]
    wheel_mount = Compound(children=[wheel_plate, *brackets], label="wheel-mount")
    bottom_deck = _frame(
        build_bottom_mount_wheel_deck(),
        (290.0, 1150.0, 242.0),
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
    )
    # Keyboard tray over the driver's lap on the right side (Elite photos: tray at
    # Z ~480, X 585..1158, Y 250..439).  Its corner clamp grips a short 4040 post
    # (Z 353..480) standing on the right side-arm beam, so the tray sits on the
    # rig instead of floating or carrying a tall riser wall.
    keyboard = Compound(
        children=[
            _frame(
                build_keyboard_tray(),
                (585.0, 250.0, 480.0),
                (1, 0, 0), (0, 1, 0), (0, 0, 1),
            ),
            Box(40.0, 40.0, 127.0).translate((580.0, 350.0, 416.5)),
        ],
        label="keyboard-tray",
    )
    mouse = _frame(
        build_mouse_tray(),
        (600.0, 520.0, 395.0),
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
    )
    cup = _frame(
        build_cup_holder(),
        (560.0, 780.0, 394.0),
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
    )
    phone = _frame(
        build_phone_holder(),
        (-205.0, 880.0, 540.0),
        (1, 0, 0), (0, 1, 0), (0, 0, 1),
    )
    # Monitor stand is modelled directly in the assembly frame (feet Y 600..1450).
    stand = build_monitor_stand()
    out: dict[str, list[Part]] = {
        # instance order: 0..4 = rails + crossmembers; 5,6 = side plates; 7 = top plate
        "rig_frame": [bodies[i] for i in (0, 1, 2, 3, 4)],
        "rig_crossbars": [bodies[i] for i in (8, 9)],
        "rig_deck": [bodies[i] for i in (5, 6, 7)],
        "uprights": [build_uprights()],
        "wheel_mount": [wheel_mount],
        "side_arm": [build_side_arm()],
        # The pull handle is black steel on the Elite photos, so it rides in the
        # black seat_sliders node; the seat_rails node is the green/black rails.
        "seat_rails": [build_seat_rails(include_handle=False)],
        "seat_sliders": [build_seat_sliders(), build_seat_pull_handle()],
        "pc_shelf": [build_pc_shelf()],
        "bottom_mount_wheel_deck": [bottom_deck],
        "keyboard_tray": [keyboard],
        "mouse_tray": [mouse],
        "cup_holder": [cup],
        "phone_holder": [phone],
        "monitor_stand": [stand],
    }

    # eRacing-Lab RS ULTIMATE Gen 2 mounted under the rig (vendored rs_ultimate @
    # 7986ca1, offset (290, 725, -300)), split into the same 32 motion-grouped
    # nodes as the rs-ultimate viewer so tools/motion.js drives every part.
    for node in RS_NODE_ORDER:
        out[node] = []
    rs_offset = Location(tuple(float(v) for v in TK_RACING_PRO_OFFSET_MM))
    for inst in build_rs_instances(RS, include_electronics=False, validate=True):
        node = _rs_viewer_node(inst)
        if node == "electronics" or node not in out:
            raise KeyError(f"unexpected RS viewer node {node!r} for {inst.name!r}")
        out[node].append(inst.body.moved(rs_offset))
    return out


def _tessellate(shapes, linear_mm: float, angular: float):
    """Return (positions Nx3, normals Nx3) in glTF Y-up metre frame."""
    positions = []
    normals = []
    solids: list = []
    for shape in shapes:
        solid_list = shape.solids()
        solids.extend(solid_list if solid_list else [shape])
    with tempfile.TemporaryDirectory(prefix="tk-viewer-") as tmp:
        for index, solid in enumerate(solids):
            stl_path = Path(tmp) / f"shape_{index}.stl"
            export_stl(solid, str(stl_path), tolerance=linear_mm, angular_tolerance=angular)
            blob = stl_path.read_bytes()
            count = struct.unpack_from("<I", blob, 80)[0]
            records = np.frombuffer(
                blob,
                dtype=np.dtype(
                    [("normal", "<f4", (3,)), ("verts", "<f4", (3, 3)), ("attr", "<u2")]
                ),
                count=count,
                offset=84,
            )
            pts = records["verts"].astype(np.float64).reshape(-1, 3)
            nrm = records["normal"].astype(np.float64)
            # model mm (X right, Y rear, Z up) -> glTF metres (Y up, -Z = rear)
            gpts = np.column_stack([pts[:, 0], pts[:, 2], -pts[:, 1]]) / 1000.0
            gn = np.column_stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]])
            positions.append(gpts)
            normals.append(np.repeat(gn, 3, axis=0))
    pos = np.vstack(positions).astype(np.float32)
    nrm = np.vstack(normals).astype(np.float32)
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    return pos, nrm.astype(np.float32)


def write_glb(path: Path, finish: str, linear_mm: float, angular: float) -> None:
    g = GLTF2()
    blob = bytearray()

    def add_view(data: bytes, target: int) -> int:
        while len(blob) % 4:
            blob.append(0)
        offset = len(blob)
        blob.extend(data)
        g.bufferViews.append(
            BufferView(buffer=0, byteOffset=offset, byteLength=len(data), target=target)
        )
        return len(g.bufferViews) - 1

    node_shapes = _node_shapes()
    materials = MATERIALS[finish]
    root_children = []
    tri_total = 0
    for node_name in NODE_ORDER:
        mat_name, rgb, metallic, roughness = materials[node_name]
        pos, nrm = _tessellate(node_shapes[node_name], linear_mm, angular)
        tri_total += len(pos) // 3
        pv = add_view(pos.tobytes(), 34962)
        nv = add_view(nrm.tobytes(), 34962)
        g.accessors.append(
            Accessor(
                bufferView=pv,
                componentType=5126,
                count=len(pos),
                type="VEC3",
                min=[float(v) for v in pos.min(axis=0)],
                max=[float(v) for v in pos.max(axis=0)],
            )
        )
        g.accessors.append(
            Accessor(bufferView=nv, componentType=5126, count=len(nrm), type="VEC3")
        )
        g.materials.append(
            Material(
                name=mat_name,
                pbrMetallicRoughness=PbrMetallicRoughness(
                    baseColorFactor=[rgb[0], rgb[1], rgb[2], 1.0],
                    metallicFactor=metallic,
                    roughnessFactor=roughness,
                ),
                doubleSided=True,
            )
        )
        g.meshes.append(
            Mesh(
                name=f"{node_name}_mesh",
                primitives=[
                    Primitive(
                        attributes=Attributes(
                            POSITION=len(g.accessors) - 2, NORMAL=len(g.accessors) - 1
                        ),
                        material=len(g.materials) - 1,
                        mode=4,
                    )
                ],
            )
        )
        g.nodes.append(Node(name=node_name, mesh=len(g.meshes) - 1))
        root_children.append(len(g.nodes) - 1)

    root_index = len(g.nodes)
    g.nodes.append(
        Node(
            name=f"tk_racing_{finish.replace('-', '_')}",
            children=root_children,
            extras={"product": "TK Racing Pro Rig", "finish": finish},
        )
    )
    g.scenes.append(Scene(name=f"tk_racing_{finish.replace('-', '_')}", nodes=[root_index]))
    g.scene = 0
    g.assets = [
        Asset(
            version="2.0",
            generator="tk-racing-pro tools/generate_viewer_models.py",
        )
    ]
    g.buffers = [Buffer(byteLength=len(blob))]
    g.set_binary_blob(bytes(blob))
    path.parent.mkdir(parents=True, exist_ok=True)
    g.save_binary(str(path))
    print(
        f"wrote {path.relative_to(ROOT)} ({len(blob) / 1e6:.2f} MB, "
        f"{tri_total} triangles, {len(root_children)} nodes)"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--finish", default="all", choices=["all", *MATERIALS])
    parser.add_argument("--linear", type=float, default=0.6, help="linear tessellation tolerance (mm)")
    parser.add_argument("--angular", type=float, default=0.55, help="angular tolerance (rad)")
    args = parser.parse_args()
    finishes = sorted(MATERIALS) if args.finish == "all" else [args.finish]
    for finish in finishes:
        write_glb(MODELS / f"tk-racing-{finish}.glb", finish, args.linear, args.angular)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
