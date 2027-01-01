<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# Third-Party Notices

First-party material is licensed as described in `NOTICE`. Third-party tools and
dependencies are **not** relicensed by the first-party licenses and are not bundled here:

| Component | Use in this repo | Third-party terms |
|---|---|---|
| [build123d](https://github.com/gumyr/build123d) | CAD modelling (via `fortney-cad`) | Apache-2.0 |
| OpenCascade (OCP / OCCT) | Geometry kernel (via `build123d`) | LGPL-2.1 with OCCT exception |
| [uv](https://docs.astral.sh/uv/) | Python environment and lockfile | Apache-2.0 / MIT |
| pytest | Tests | MIT |
| numpy, pygltflib | GLB generation for the hardware viewer (`tools/`) | BSD-3-Clause / MIT |
| [hardware-viewer](https://github.com/FortneyManufacturingLLC/hardware-viewer) | Shared viewer shell/engine embedded into `docs/index.html` and `exports/tk-racing-pro-viewer.html` | GPL-3.0-only (engine); brand marks all rights reserved; embedded in the viewer HTML by its own builder |

First-party vendored code (not third-party):

- `src/rs_ultimate/` is a synced copy of the first-party Fortney **RS ULTIMATE Gen 2**
  reference CAD package from the sibling `rs-ultimate` repository, vendored at commit
  `7986ca1` (geometry CERN-OHL-S-2.0, Python scripts/tests GPL-3.0-only; no third-party
  code added beyond the shared dependencies listed above). It is used only by
  `tools/generate_viewer_models.py` to show the RS ULTIMATE mounted under the rig.
- `tools/motion.js` is the 6-DOF motion / actuator-spacing driver from the sibling
  `rs-ultimate` repository at commit `7986ca1`, adapted to the TK Racing Pro frame
  (GPL-3.0-only).

Add a row here with source and license before adding any third-party CAD, images or code.
