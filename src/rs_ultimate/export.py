# SPDX-License-Identifier: GPL-3.0-only
"""Regenerate the committed CAD exports for the RS ULTIMATE Gen 2.

Run from the repository root:

    uv run python -m rs_ultimate.export

Writes under ``exports/``:

* ``rs-ultimate.step``                    - full mechanical kit (53 solids; 7 two-piece actuators)
* ``rs-ultimate-platform.step``           - aluminium extrusion platform only (19 solids)
* ``rs-ultimate-with-electronics.step``   - mechanical kit + controller/drivers/PSU (62 solids)
* ``parts/<part-key>.step``               - one STEP per unique part design (21 files)
* ``chassis/<preset>-overlay.step``       - cockpit base-frame overlay(s) on the upper layer
* ``chassis/<preset>-fit.json``           - fit report(s) for the chassis presets
* ``chassis/<preset>-on-platform.step``   - RS platform + chassis overlay (presets)
* ``chassis/chassis-fits.json``           - all preset fit reports
* ``metrics.json`` / ``bom.json``

The RS model is a best-effort community reference, not a vendor drawing set.
"""
from __future__ import annotations

import json
from pathlib import Path

from fortney_cad import export_step, shape_metrics

from .chassis import (
    CHASSIS_PRESETS,
    build_chassis_overlay,
    build_with_chassis,
    check_all_presets,
)
from .model import (
    bom,
    build_assembly,
    build_platform_assembly,
    build_unique_parts,
)
from .params import RS

ROOT = Path(__file__).resolve().parents[2]
EXPORTS = ROOT / "exports"
PARTS = EXPORTS / "parts"
CHASSIS = EXPORTS / "chassis"


def _write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    EXPORTS.mkdir(parents=True, exist_ok=True)
    PARTS.mkdir(parents=True, exist_ok=True)
    CHASSIS.mkdir(parents=True, exist_ok=True)

    platform = build_platform_assembly(RS)
    export_step(platform, EXPORTS / "rs-ultimate-platform.step")
    print(f"wrote exports/rs-ultimate-platform.step ({len(platform.solids())} solids)")

    assembly = build_assembly(RS)
    export_step(assembly, EXPORTS / "rs-ultimate.step")
    print(f"wrote exports/rs-ultimate.step ({len(assembly.solids())} solids)")

    with_electronics = build_assembly(RS, include_electronics=True)
    export_step(with_electronics, EXPORTS / "rs-ultimate-with-electronics.step")
    print(f"wrote exports/rs-ultimate-with-electronics.step ({len(with_electronics.solids())} solids)")

    parts = build_unique_parts(RS)
    part_metrics: dict[str, dict] = {}
    for key in sorted(parts):
        part = parts[key]
        export_step(part, PARTS / f"{key}.step")
        part_metrics[key] = shape_metrics(part)
        print(f"wrote exports/parts/{key}.step ({part_metrics[key]['volume_mm3']:.1f} mm^3)")

    reports = check_all_presets(RS)
    chassis_metrics: dict[str, dict] = {}
    for key, spec in CHASSIS_PRESETS.items():
        report = reports[key]
        _write_json(CHASSIS / f"{key}-fit.json", report.to_dict())
        overlay = build_chassis_overlay(spec, spec.params(RS))
        export_step(overlay, CHASSIS / f"{key}-overlay.step")
        chassis_metrics[f"{key}-overlay"] = shape_metrics(overlay)
        print(
            f"wrote exports/chassis/{key}-fit.json and {key}-overlay.step "
            f"({'ok' if report.ok else 'ERRORS: ' + '; '.join(c.message for c in report.errors)})"
        )
        # platform + chassis overlay for the fully dimensioned presets
        if not spec.approx:
            on_platform = build_with_chassis(spec, RS)
            export_step(on_platform, CHASSIS / f"{key}-on-platform.step")
            chassis_metrics[f"{key}-on-platform"] = shape_metrics(on_platform)
            print(f"wrote exports/chassis/{key}-on-platform.step ({len(on_platform.solids())} solids)")
    _write_json(
        CHASSIS / "chassis-fits.json",
        {key: report.to_dict() for key, report in reports.items()},
    )

    metrics = {
        "platform": shape_metrics(platform),
        "assembly": shape_metrics(assembly),
        "assembly_with_electronics": shape_metrics(with_electronics),
        "parts": part_metrics,
        "chassis": chassis_metrics,
        "spacing_limits_mm": {k: list(v) for k, v in RS.spacing_limits_mm().items()},
    }
    _write_json(EXPORTS / "metrics.json", metrics)
    _write_json(EXPORTS / "bom.json", bom(RS))
    print("wrote exports/metrics.json, exports/bom.json and exports/chassis/chassis-fits.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
