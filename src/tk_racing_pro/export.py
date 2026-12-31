# SPDX-License-Identifier: GPL-3.0-only
"""Regenerate the committed CAD exports for the TK Racing Pro.

Run from the repository root:

    uv run python -m tk_racing_pro.export

Writes the 1:1 assembly STEP, one STEP per unique part, ``metrics.json`` and
``bom.json`` under ``exports/``.  The reusable CAD workflow reruns this and fails
when the committed files differ.
"""
from __future__ import annotations

import json
from pathlib import Path

from fortney_cad import export_step, shape_metrics

from .accessories import build_accessories
from .model import bom, build_assembly, build_parts
from .params import VARIANTS

ROOT = Path(__file__).resolve().parents[2]
EXPORTS = ROOT / "exports"
PARTS = EXPORTS / "parts"
ACCESSORIES = EXPORTS / "accessories"


def _write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    params = VARIANTS["standard"]
    EXPORTS.mkdir(parents=True, exist_ok=True)
    PARTS.mkdir(parents=True, exist_ok=True)

    assembly = build_assembly(params)
    export_step(assembly, EXPORTS / "tk-racing-pro.step")
    print(f"wrote exports/tk-racing-pro.step ({len(assembly.solids())} solids)")

    parts = build_parts(params)
    part_metrics: dict[str, dict] = {}
    for key in sorted(parts):
        part = parts[key]
        export_step(part, PARTS / f"{key}.step")
        part_metrics[key] = shape_metrics(part)
        print(f"wrote exports/parts/{key}.step ({part_metrics[key]['volume_mm3']} mm^3)")

    acc_metrics: dict[str, dict] = {}
    ACCESSORIES.mkdir(parents=True, exist_ok=True)
    for key, acc in build_accessories().items():
        export_step(acc, ACCESSORIES / f"{key}.step")
        acc_metrics[key] = shape_metrics(acc)
        print(f"wrote exports/accessories/{key}.step ({acc_metrics[key]['volume_mm3']} mm^3)")

    metrics = {
        "assembly": shape_metrics(assembly),
        "parts": part_metrics,
        "accessories": acc_metrics,
    }
    _write_json(EXPORTS / "metrics.json", metrics)
    _write_json(EXPORTS / "bom.json", bom(params))
    print("wrote exports/metrics.json and exports/bom.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
