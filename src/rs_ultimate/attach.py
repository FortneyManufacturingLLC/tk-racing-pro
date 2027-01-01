# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Attach the RS ULTIMATE Gen 2 beneath a TK Racing Pro cockpit rig.

The TK Racing Pro reference CAD (``FortneyManufacturingLLC/tk-racing-pro``,
sibling repository ``../tk-racing-pro``) uses its own assembly frame: +X across
the rig (base frame X 0..580, wheel-deck side plates to 590), +Y from the
pedal end to the wheel-deck end, +Z up, origin at the front-left-bottom corner
of the 40120 base frame.  Its base frame is 580 x 1450 x 120 mm (two 40120
side rails at X 0..40 and 540..580, three 500 mm 40120 crossmembers).

The RS ULTIMATE is in the centred frame of :mod:`rs_ultimate.params`.  In the
mounted configuration the cockpit's 40-series base frame is clamped alongside
the four vertical RS actuators (which stand on the suspension pucks at the
platform corners), with its underside at RS Z 300 mm (130 mm above the E-rail
tops):

* RS origin maps to TK frame **(290, 725, -300)** - the base-frame centreline
  (X = 290, Y = 725) with the rig base-frame underside (rig Z = 0) at
  RS Z = 300;
* the rig base frame is carried by the vertical actuators, not resting on the
  platform: its side rails (X 0..40 / 540..580, Y 0..1450, rig Z 0..120 = RS
  Z 300..420) run alongside and overlap the actuator bodies (actuators span
  rig Z -100..480 = RS Z 200..780; the frame overlaps the front cap/body from
  RS 318 to 420).  The 300 mm mounting height clears the full heave / pitch /
  roll envelope: the pucks top out at RS 200, heave -75 lowers the frame to
  225 mm, and the tilted 40120 frame (its rear/front crossmembers reach
  Y +/-725, beyond the +/-510 actuator row) still keeps at least ~25 mm to the
  pucks / E rails at every spacing and pose.  The earlier 220 mm position
  (50 mm above the E rails) failed by ~55 mm at full lean + heave;
  at the "resting on the E rails" height (offset Z = -170) the rig's middle
  crossmember would cut through the surge actuator.  The rig side rails sit
  directly above the E rails' outer bands (RS X +/-250..290, top at RS Z 170 =
  rig Z -130), matching the ``tk-racing-pro`` chassis overlay preset in X/Y;
* the four vertical RS actuators at RS (+/-376, +/-510) land at TK frame
  (-86, 215), (666, 215), (-86, 1235) and (666, 1235): outboard of the base
  side rails with a 46 mm body gap (one eRacing-Lab 40 mm universal spacer);
* vertical actuators span rig Z -100..480 (RS Z 200..780); the aluminium
  platform spans rig Z -300..-130 and the TL/Surge hardware stays below rig
  Z -84.  Checked by boolean intersection: no RS body overlaps any TK Racing
  Pro rig node (rig frame, uprights, wheel mount, side arm, seat rails, PC
  shelf, keyboard/mouse tray, cup/phone holder, monitor stand).

:func:`rs_nodes_in_tk_frame` returns the two groups used as viewer layers in
``tk-racing-pro``:

``rs_vertical_actuators``
    the four vertical RS actuators, each now two solids (cylinder assembly +
    piston rod with conical foot): 8 solids;
``rs_bottom_assembly``
    everything else in the mechanical kit: the 11-extrusion aluminium platform
    with its 8 corner brackets, sliding plates, slick tyres, suspension pucks,
    Omni Pod, pivot bridge, the 2 Traction-Loss + 1 Surge actuators (each a
    cylinder assembly + piston rod) and their clamps (45 solids).  Electronics
    are not included.
"""
from __future__ import annotations

from build123d import Location, Part

from .model import AssemblyInstance, build_instances
from .params import RS, RSParams

#: TK Racing Pro base frame envelope (from the tk-racing-pro reference CAD).
TK_RACING_PRO_BASE_WIDTH_MM = 580.0
TK_RACING_PRO_BASE_LENGTH_MM = 1450.0

#: Rig-frame position of the RS ULTIMATE origin in the mounted configuration.
TK_RACING_PRO_OFFSET_MM: tuple[float, float, float] = (
    TK_RACING_PRO_BASE_WIDTH_MM / 2.0,  # 290 mm: centreline across the rig
    TK_RACING_PRO_BASE_LENGTH_MM / 2.0,  # 725 mm: centreline along the rig
    -RS.z_mounted_base_mm,  # rig underside at RS Z 300: clears the full motion envelope
)

#: Viewer node names used by tk-racing-pro.
RIG_VERTICAL_ACTUATORS_NODE = "rs_vertical_actuators"
RIG_BOTTOM_ASSEMBLY_NODE = "rs_bottom_assembly"


def rs_instances_in_tk_frame(
    p: RSParams = RS,
    offset_mm: tuple[float, float, float] = TK_RACING_PRO_OFFSET_MM,
    validate: bool = True,
) -> list[AssemblyInstance]:
    """RS ULTIMATE mechanical instances moved into the TK Racing Pro frame."""
    loc = Location((float(offset_mm[0]), float(offset_mm[1]), float(offset_mm[2])))
    moved: list[AssemblyInstance] = []
    for inst in build_instances(p, include_electronics=False, validate=validate):
        moved.append(
            AssemblyInstance(inst.name, inst.part_key, inst.group, inst.body.moved(loc))
        )
    return moved


def rs_nodes_in_tk_frame(
    p: RSParams = RS,
    offset_mm: tuple[float, float, float] = TK_RACING_PRO_OFFSET_MM,
) -> dict[str, list[Part]]:
    """Two viewer-node shape lists placed in the TK Racing Pro rig frame."""
    nodes: dict[str, list[Part]] = {
        RIG_VERTICAL_ACTUATORS_NODE: [],
        RIG_BOTTOM_ASSEMBLY_NODE: [],
    }
    for inst in rs_instances_in_tk_frame(p, offset_mm):
        node = (
            RIG_VERTICAL_ACTUATORS_NODE
            if inst.name.startswith("vertical-actuator")
            else RIG_BOTTOM_ASSEMBLY_NODE
        )
        nodes[node].append(inst.body)
    return nodes


__all__ = [
    "RIG_BOTTOM_ASSEMBLY_NODE",
    "RIG_VERTICAL_ACTUATORS_NODE",
    "TK_RACING_PRO_BASE_LENGTH_MM",
    "TK_RACING_PRO_BASE_WIDTH_MM",
    "TK_RACING_PRO_OFFSET_MM",
    "rs_instances_in_tk_frame",
    "rs_nodes_in_tk_frame",
]
