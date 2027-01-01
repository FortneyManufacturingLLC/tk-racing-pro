# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Cockpit (chassis) adaptation for the eRacing-Lab RS ULTIMATE Gen 2.

The RS ULTIMATE does not include a cockpit: the four vertical RS actuators are
clamped to the cockpit's own 40-series base frame and the aluminium platform
sits beneath it.  eRacing-Lab's published requirement for that interface is:

* distance between the left and right vertical actuators: **660-830 mm**;
* distance between the front and rear vertical actuators: **1020-1100 mm**;
* a cockpit with a **40-series aluminium base frame** (Sim-Lab P1-X Pro,
  Trak Racer TR160S / TR120S / TR80S, ASR Pro / 4 / 3 / K, DIY frames).

This module turns those requirements into adjustable parameters:

* :class:`ChassisSpec` describes a cockpit base frame (side-rail profile and
  centreline spacing, length, crossmembers) and where its four vertical
  actuators sit.
* :data:`CHASSIS_PRESETS` holds presets for a generic DIY frame, the TK Racing
  Pro, the Sim-Lab P1X Pro and the Trak Racer TR160 family.
* :func:`build_chassis_overlay` builds the cockpit base frame as reference
  geometry sitting on top of the upper layer (Z = 170 mm) so you can see how a
  given chassis lines up with the platform.
* :func:`check_chassis` returns a :class:`FitReport` with pass / warning /
  error checks: actuator spacing against both eRacing-Lab's range and the
  platform's realisable range, actuator-to-side-rail clearance, required 40 mm
  spacers, side-rail support on the E rails and rail reach at the corners.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace

from build123d import Compound, Location, Part
from OCP.gp import gp_Trsf
from OCP.TopLoc import TopLoc_Location

from .params import (
    RS,
    SPACER_MAX_COUNT,
    SPACER_STEP_MM,
    RSParams,
)
from .profiles import extrude_profile, profile_spec

# local x -> +Z (profile width), local y -> +X (40 mm), local z -> +Y (length)
_SIDE_FRAME = ((0.0, 0.0, 1.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
# local x -> -Z, local y -> +Y, local z -> +X (length); top face at origin z
_CROSS_FRAME = ((0.0, 0.0, -1.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))


def _placed(shape: Part, origin, ex, ey, ez) -> Part:
    trsf = gp_Trsf()
    trsf.SetValues(
        ex[0], ey[0], ez[0], origin[0],
        ex[1], ey[1], ez[1], origin[1],
        ex[2], ey[2], ez[2], origin[2],
    )
    return shape.moved(Location(TopLoc_Location(trsf)))


@dataclass(frozen=True)
class ChassisSpec:
    """One cockpit base frame and its vertical-actuator spacing.

    All dimensions are in the RS platform frame: X across the cockpit, +Y
    toward the rear, origin at the centre of the platform.  The chassis rests
    on the upper-layer E rails with its base-rail underside at Z = 170 mm.

    ``side_profile`` / ``cross_profile`` are 40-series profile names from
    :mod:`rs_ultimate.profiles`.  A side rail is placed with the profile's
    40 mm side across X and its wide side vertical (e.g. ``40120`` gives a
    40 mm wide x 120 mm tall side rail; ``40160`` gives 40 x 160 mm).
    Crossmembers span between the side rails' inner faces and are hung from
    the rail-top plane (top flush with the side rails, as on the TK Racing Pro).
    """

    key: str
    name: str
    side_profile: str = "4040"
    cross_profile: str = "4040"
    rail_centre_x_mm: float = 280.0  # left/right side-rail centreline, |X|
    length_mm: float = 1400.0  # side-rail length
    rail_centre_y_mm: float = 0.0  # Y centre of the side rails
    crossmember_centres_y_mm: tuple[float, ...] = ()
    actuator_spacing_x_mm: float = 752.0  # left-right vertical actuators
    actuator_spacing_y_mm: float = 1020.0  # front-rear vertical actuators
    spacer_mm: float = 0.0  # fitted 40 mm actuator spacers (0..160 in 40 mm steps)
    approx: bool = True
    source: str = ""
    notes: str = ""

    # --- derived dimensions ------------------------------------------------
    @property
    def side_width_x_mm(self) -> float:
        """Side-rail width in X (the 40 mm side of the profile)."""
        return profile_spec(self.side_profile).height_mm

    @property
    def side_height_z_mm(self) -> float:
        """Side-rail height in Z (profile width: 40 / 80 / 120 / 160 mm)."""
        return profile_spec(self.side_profile).width_mm

    @property
    def cross_width_y_mm(self) -> float:
        return profile_spec(self.cross_profile).height_mm

    @property
    def cross_height_z_mm(self) -> float:
        return profile_spec(self.cross_profile).width_mm

    @property
    def outer_width_x_mm(self) -> float:
        return 2.0 * self.rail_centre_x_mm + self.side_width_x_mm

    @property
    def rail_x_range_mm(self) -> tuple[float, float]:
        """X range of the right-hand side rail (mirror for the left)."""
        half = self.side_width_x_mm / 2.0
        return (self.rail_centre_x_mm - half, self.rail_centre_x_mm + half)

    @property
    def rail_y_range_mm(self) -> tuple[float, float]:
        half = self.length_mm / 2.0
        return (self.rail_centre_y_mm - half, self.rail_centre_y_mm + half)

    def params(self, base: RSParams = RS) -> RSParams:
        """Return validated RS parameters with this chassis's actuator spacing."""
        return replace(
            base,
            actuator_spacing_x_mm=float(self.actuator_spacing_x_mm),
            actuator_spacing_y_mm=float(self.actuator_spacing_y_mm),
        ).validate()

    def with_actuator_spacing(self, x_mm: float, y_mm: float) -> ChassisSpec:
        """Return a copy of this preset with a different actuator spacing."""
        return replace(
            self, actuator_spacing_x_mm=float(x_mm), actuator_spacing_y_mm=float(y_mm)
        )


# ---------------------------------------------------------------------------
# Presets
# ---------------------------------------------------------------------------

CHASSIS_PRESETS: dict[str, ChassisSpec] = {
    "generic-40-series": ChassisSpec(
        key="generic-40-series",
        name="Generic 40-series cockpit (template)",
        side_profile="4040",
        cross_profile="4040",
        rail_centre_x_mm=280.0,
        length_mm=1400.0,
        crossmember_centres_y_mm=(-600.0, 0.0, 600.0),
        approx=True,
        source="Template values: 40 x 40 mm rails, 600 mm overall width, 1400 mm long.",
        notes="Edit the fields to match your own 40-series frame.",
    ),
    "tk-racing-pro": ChassisSpec(
        key="tk-racing-pro",
        name="TK Racing Pro / Elite (and Fortney sim-rig) base frame",
        side_profile="40120",
        cross_profile="40120",
        rail_centre_x_mm=270.0,
        length_mm=1450.0,
        crossmember_centres_y_mm=(-705.0, -255.0, 705.0),
        actuator_spacing_x_mm=752.0,
        actuator_spacing_y_mm=1020.0,
        approx=False,
        source=(
            "FortneyManufacturingLLC/tk-racing-pro reference CAD: 580 x 1450 mm base, "
            "two 40120 x 1450 side rails (40 mm wide x 120 mm tall) and three "
            "40120 x 500 crossmembers at 20 / 470 / 1430 mm from the front."
        ),
        notes="Default spacing 752 x 1020 mm leaves 46 mm to the rail face: one 40 mm spacer.",
    ),
    "sim-lab-p1x-pro": ChassisSpec(
        key="sim-lab-p1x-pro",
        name="Sim-Lab P1X Pro",
        side_profile="40160",
        cross_profile="40160",
        rail_centre_x_mm=270.0,
        length_mm=1350.0,
        crossmember_centres_y_mm=(),
        approx=True,
        source=(
            "Sim-Lab published dimensions: 1350 mm long x 580 mm wide (680 mm widest), "
            "base profile 160 x 40 mm."
        ),
        notes="Crossmember positions are not published; the overlay draws the two side rails only.",
    ),
    "trak-racer-tr160": ChassisSpec(
        key="trak-racer-tr160",
        name="Trak Racer TR160 / TR160S",
        side_profile="40160",
        cross_profile="40160",
        rail_centre_x_mm=270.0,
        length_mm=1400.0,
        crossmember_centres_y_mm=(),
        approx=True,
        source=(
            "Trak Racer TR160 / TR160S: 160 x 40 mm base profile, 580 mm wide x 1400 mm "
            "long (published TR160 V5 figures; TR160S shares the 160 x 40 'wide-body' base)."
        ),
        notes="Crossmember positions are not published; the overlay draws the two side rails only.",
    ),
}


# ---------------------------------------------------------------------------
# Overlay geometry
# ---------------------------------------------------------------------------


def build_chassis_overlay(
    spec: ChassisSpec, p: RSParams = RS, z_base_mm: float | None = None
) -> Compound:
    """Cockpit base frame as reference geometry resting on the upper layer."""
    z0 = p.z_e_top_mm if z_base_mm is None else float(z_base_mm)
    parts: list[Part] = []
    sw = spec.side_width_x_mm
    for sign in (-1.0, 1.0):
        origin = (
            sign * spec.rail_centre_x_mm - sw / 2.0,
            spec.rail_centre_y_mm - spec.length_mm / 2.0,
            z0,
        )
        parts.append(_placed(extrude_profile(spec.side_profile, spec.length_mm), origin, *_SIDE_FRAME))
    span = 2.0 * spec.rail_centre_x_mm - sw
    cw = spec.cross_width_y_mm
    ch = spec.cross_height_z_mm
    for yc in spec.crossmember_centres_y_mm:
        origin = (-span / 2.0, yc - cw / 2.0, z0 + ch)
        parts.append(_placed(extrude_profile(spec.cross_profile, span), origin, *_CROSS_FRAME))
    return Compound(children=parts, label=f"chassis-overlay-{spec.key}")


def build_with_chassis(
    spec: ChassisSpec,
    p: RSParams = RS,
    include_electronics: bool = False,
) -> Compound:
    """RS ULTIMATE assembly plus the chassis reference overlay on top of it."""
    from .model import build_assembly

    sp = spec.params(p)
    kit = build_assembly(sp, include_electronics=include_electronics)
    overlay = build_chassis_overlay(spec, sp)
    children = list(kit.children) + list(overlay.children)
    return Compound(children=children, label=f"RS ULTIMATE on {spec.key}")


# ---------------------------------------------------------------------------
# Fit checks
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FitCheck:
    name: str
    status: str  # "ok" | "note" | "warning" | "error"
    message: str


@dataclass(frozen=True)
class FitReport:
    chassis: ChassisSpec
    checks: tuple[FitCheck, ...]

    @property
    def ok(self) -> bool:
        return not any(c.status == "error" for c in self.checks)

    @property
    def errors(self) -> list[FitCheck]:
        return [c for c in self.checks if c.status == "error"]

    @property
    def warnings(self) -> list[FitCheck]:
        return [c for c in self.checks if c.status == "warning"]

    def to_dict(self) -> dict:
        return {
            "chassis": asdict(self.chassis),
            "ok": self.ok,
            "checks": [asdict(c) for c in self.checks],
        }


def _check(name: str, status: str, message: str) -> FitCheck:
    return FitCheck(name=name, status=status, message=message)


def check_chassis(spec: ChassisSpec, p: RSParams = RS) -> FitReport:
    """Check a chassis spec against eRacing-Lab's requirements and the platform."""
    sp = replace(
        p,
        actuator_spacing_x_mm=float(spec.actuator_spacing_x_mm),
        actuator_spacing_y_mm=float(spec.actuator_spacing_y_mm),
    )
    lim = sp.spacing_limits_mm()
    x = spec.actuator_spacing_x_mm
    y = spec.actuator_spacing_y_mm
    checks: list[FitCheck] = []

    # --- 1/2: vertical actuator spacing ----------------------------------
    for axis, value, label in (("x", x, "left-right"), ("y", y, "front-rear")):
        spec_lo, spec_hi = lim[f"{axis}_spec"]
        eff_lo, eff_hi = lim[f"{axis}_effective"]
        mod_lo, mod_hi = lim[f"{axis}_model"]
        if not (spec_lo - 1e-9 <= value <= spec_hi + 1e-9):
            checks.append(
                _check(
                    f"actuator spacing ({label})",
                    "error",
                    f"{value:g} mm is outside eRacing-Lab's published {spec_lo:g}-{spec_hi:g} mm range.",
                )
            )
        elif not (eff_lo - 1e-9 <= value <= eff_hi + 1e-9):
            checks.append(
                _check(
                    f"actuator spacing ({label})",
                    "error",
                    f"{value:g} mm is within eRacing-Lab's {spec_lo:g}-{spec_hi:g} mm range but outside "
                    f"this reference geometry's realisable {eff_lo:g}-{eff_hi:g} mm "
                    f"(geometry limits {mod_lo:g}-{mod_hi:g} mm): the slick ring / puck would leave "
                    "its D beam or sliding plate, or hit an E rail.",
                )
            )
        else:
            checks.append(
                _check(
                    f"actuator spacing ({label})",
                    "ok",
                    f"{value:g} mm is inside eRacing-Lab's {spec_lo:g}-{spec_hi:g} mm range and the "
                    f"platform's realisable {eff_lo:g}-{eff_hi:g} mm range.",
                )
            )

    # --- 3: actuator body to side rail clearance and spacers ---------------
    rail_lo, rail_hi = spec.rail_x_range_mm
    mount_half = p.actuator_mount_size_mm / 2.0
    body_half = p.actuator_size_mm / 2.0
    act_inner_mount = x / 2.0 - mount_half
    act_inner_body = x / 2.0 - body_half
    gap_body = act_inner_body - rail_hi
    gap_mount = act_inner_mount - rail_hi
    if spec.spacer_mm < -1e-9 or (spec.spacer_mm % SPACER_STEP_MM) > 1e-9 or spec.spacer_mm > SPACER_MAX_COUNT * SPACER_STEP_MM:
        checks.append(
            _check(
                "actuator spacers",
                "warning",
                f"spacer_mm={spec.spacer_mm:g} should be 0, 40, 80, 120 or 160 mm (eRacing-Lab's 40 mm universal spacers).",
            )
        )
    if gap_body < -1e-9:
        checks.append(
            _check(
                "actuator-to-rail clearance",
                "error",
                f"The 80 mm actuator body (inner face at X={act_inner_body:.1f} mm) overlaps the "
                f"{spec.side_profile} side rail (outer face at X={rail_hi:.1f} mm) by {-gap_body:.1f} mm in plan. "
                "Increase the actuator spacing or move the side rails inboard.",
            )
        )
    else:
        needed = sp.suggested_spacer_count(gap_body)
        suggested = needed * SPACER_STEP_MM
        if gap_body > SPACER_MAX_COUNT * SPACER_STEP_MM + SPACER_STEP_MM:
            status = "warning"
            tail = (
                f"more than four 40 mm spacers ({SPACER_MAX_COUNT * SPACER_STEP_MM:g} mm) would be needed; "
                "check the brackets or move the side rails outboard."
            )
        elif gap_body > SPACER_MAX_COUNT * SPACER_STEP_MM:
            status = "warning"
            tail = (
                f"{needed} x 40 mm spacers would exceed eRacing-Lab's 80 x 160 mm 4-pack; "
                "check the brackets or move the side rails outboard."
            )
        else:
            status = "ok"
            tail = (
                f"{needed} x 40 mm spacer(s) ({suggested:g} mm) suggested, leaving "
                f"{gap_body - suggested:.1f} mm for the brackets."
                if needed
                else "no 40 mm spacer needed (brackets only)."
            )
        msg = (
            f"Clearance between the 80 mm actuator body and the outer face of the "
            f"{spec.side_profile} side rail is {gap_body:.1f} mm (84 mm mount block: {gap_mount:.1f} mm). {tail}"
        )
        if spec.spacer_mm > 0 and spec.spacer_mm > gap_body + 0.5:
            status = "warning"
            msg += f" Fitted spacer stack ({spec.spacer_mm:g} mm) is thicker than the gap and would clash."
        checks.append(_check("actuator-to-rail clearance", status, msg))

    # --- 4: side rails run past all four actuator corners ------------------
    rail_y0, rail_y1 = spec.rail_y_range_mm
    act_y = y / 2.0
    if rail_y0 <= -act_y and rail_y1 >= act_y:
        checks.append(
            _check(
                "side-rail reach",
                "ok",
                f"Side rails span Y {rail_y0:.1f}..{rail_y1:.1f} mm and pass all four actuator "
                f"positions at Y = +/-{act_y:g} mm.",
            )
        )
    else:
        checks.append(
            _check(
                "side-rail reach",
                "warning",
                f"Side rails span Y {rail_y0:.1f}..{rail_y1:.1f} mm, so the actuators at "
                f"Y = +/-{act_y:g} mm are not both beside a side rail; extend the rails or add brackets.",
            )
        )

    # --- 5: chassis side rails sit over the E rails (platform support) ----
    e_lo = sp.profiles.e_rail_gap_mm / 2.0
    e_hi = sp.profiles.e_rail_outer_x_mm
    overlap = max(0.0, min(rail_hi, e_hi) - max(rail_lo, e_lo))
    if overlap > 0.0:
        checks.append(
            _check(
                "E-rail support",
                "ok",
                f"Chassis side rails (X {rail_lo:.1f}..{rail_hi:.1f} mm) sit over the platform's E rails "
                f"(X {e_lo:g}..{e_hi:g} mm) by {overlap:.1f} mm per side.",
            )
        )
    else:
        checks.append(
            _check(
                "E-rail support",
                "warning",
                f"Chassis side rails (X {rail_lo:.1f}..{rail_hi:.1f} mm) do not overlap the platform's "
                f"E rails (X {e_lo:g}..{e_hi:g} mm); support would rely on other rails, brackets or the actuators.",
            )
        )

    # --- 6: chassis length vs platform (informational) ----------------------
    delta = (spec.length_mm - sp.profiles.bottom_length_mm) / 2.0
    if delta > 0:
        msg = (
            f"Chassis base is {spec.length_mm:g} mm long vs the {sp.profiles.bottom_length_mm:g} mm platform: "
            f"{delta:.1f} mm overhang at each end (normal: the cockpit frame is longer than the motion platform)."
        )
    else:
        msg = (
            f"Chassis base is {spec.length_mm:g} mm long vs the {sp.profiles.bottom_length_mm:g} mm platform: "
            f"{abs(delta):.1f} mm inside the platform footprint at each end."
        )
    checks.append(_check("chassis length", "note", msg))

    # --- 7: crossmembers inside the rail length ------------------------------
    if spec.crossmember_centres_y_mm:
        stray = [yc for yc in spec.crossmember_centres_y_mm if not (rail_y0 + spec.cross_width_y_mm / 2.0 <= yc <= rail_y1 - spec.cross_width_y_mm / 2.0)]
        if stray:
            checks.append(
                _check(
                    "crossmembers",
                    "warning",
                    f"Crossmembers at Y = {stray} fall outside the side rails' Y range {rail_y0:.1f}..{rail_y1:.1f} mm.",
                )
            )
        else:
            checks.append(
                _check(
                    "crossmembers",
                    "ok",
                    f"{len(spec.crossmember_centres_y_mm)} crossmember(s) of {spec.cross_profile} fit between "
                    f"the side rails ({2.0 * spec.rail_centre_x_mm - spec.side_width_x_mm:g} mm span).",
                )
            )

    return FitReport(chassis=spec, checks=tuple(checks))


def check_all_presets(p: RSParams = RS) -> dict[str, FitReport]:
    return {key: check_chassis(spec, p) for key, spec in CHASSIS_PRESETS.items()}


__all__ = [
    "CHASSIS_PRESETS",
    "ChassisSpec",
    "FitCheck",
    "FitReport",
    "build_chassis_overlay",
    "build_with_chassis",
    "check_all_presets",
    "check_chassis",
]
