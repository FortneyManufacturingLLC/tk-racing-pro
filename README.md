<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# TK Racing Pro — open-source reference CAD

<p align="center">
  <img src="docs/images/rig-iso.png" alt="TK Racing Pro sim rig cockpit rebuilt as a parametric build123d model: 40-series aluminium extrusion frame with a wheel deck on the rear half" width="920">
</p>

<p align="center">
  <a href="https://github.com/gumyr/build123d"><img alt="CAD: build123d" src="https://img.shields.io/badge/CAD-build123d-19457D?style=flat-square&labelColor=BCC4CC"></a>
  <a href="https://github.com/FortneyManufacturingLLC/fortney-cad"><img alt="Toolkit: fortney-cad v0.1.4" src="https://img.shields.io/badge/toolkit-fortney--cad%20v0.1.4-19457D?style=flat-square&labelColor=BCC4CC"></a>
  <img alt="Bodies: 10 (7 extrusions, 3 plates)" src="https://img.shields.io/badge/bodies-10%20(7%20extrusions%20%2B%203%20plates)-19457D?style=flat-square&labelColor=BCC4CC">
  <img alt="Verified against Fusion 360 capture" src="https://img.shields.io/badge/match-Fusion%20capture%2010%2F12%20%2B%204040%20fix-2F855A?style=flat-square&labelColor=BCC4CC">
  <a href="LICENSE"><img alt="License: CERN-OHL-S-2.0" src="https://img.shields.io/badge/license-CERN--OHL--S--2.0-2F855A?style=flat-square&labelColor=BCC4CC"></a>
</p>

> **Unofficial community reference.** This repository is an independent, open-source
> parametric reference CAD reconstruction of the **TK Racing Pro** simulator cockpit.
> It is not affiliated with, sponsored by or endorsed by TK Racing. "TK Racing",
> "TK Racing Pro" and related marks belong to their respective owner and are used only
> to identify the product this project documents. See [`TRADEMARKS.md`](TRADEMARKS.md).

This is a **reference model**: the frame, plates and hardware-free assembly of the
TK Racing Pro cockpit, written in Python with [build123d](https://build123d.readthedocs.io/)
on the shared [`fortney-cad`](https://github.com/FortneyManufacturingLLC/fortney-cad)
toolkit. It reproduces our Fusion 360 design capture
([`reference/fusion-v1.0/Sim Rig.step`](reference/fusion-v1.0)) as a ten-body aluminium
chassis (seven 40-series T-slot extrusions and three plates in two designs), with two
deliberate changes: the capture's two transducer mounting plates were removed by request,
and its McMaster-Carr 4040 crossbars were imported at 96.731 % scale, so the model uses
true 40 x 40 mm members instead. The Pro Rig superstructure, Elite Rig monitor stand and
accessories are then added from the Micro Center product photos and dimension drawings,
pixel-measured against the 40/80/120 mm extrusion references.

The model is a reference/measurement baseline, not a product. Fortney's own modifications
to this rig live in the separate [`sim-rig`](https://github.com/FortneyManufacturingLLC/sim-rig)
repository, which builds on this reference.

## Interactive 3D viewer

Open [`docs/index.html`](docs/index.html) in a browser (works offline from disk, or via
GitHub Pages with `.github/workflows/pages.yml`) - it is the self-contained FortneyMFG
[`hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer) page.
The same file is also written to `exports/tk-racing-pro-viewer.html`.

What you can do in it:

- Switch **Colourway** between the black **Pro Rig** and the green/yellow **Elite Rig**.
- Toggle the **15 rig/accessory nodes** (base frame, 4040 crossbars, wheel deck plates,
  uprights, wheel mount plate, side arm, seat rails + corner brackets, seat sliders +
  release bar + black pull handle, computer shelf, keyboard tray, mouse tray, cup holder,
  phone holder, bottom-mount wheel deck, triple monitor stand) and the **18 RS ULTIMATE
  Gen 2 category layers** under the rig.  The RS kit is split into **30 motion-grouped
  GLB nodes** (45 GLB nodes in total): bottom / upper frames and corner brackets, four
  slick rings, four suspension pucks, four vertical actuator bodies, four vertical
  actuator piston rods, Slick Pod, pivot bridge, TL rear/front and Surge actuators each
  as cylinder assembly + piston rod, upper clevises and lower mounts.
- Use the **6-DOF motion & actuator spacing** panel: six normally-centred pose sliders
  (heave ±75 mm, pitch / roll with ranges that follow the spacing, surge ±50 mm,
  sway ±50 mm, yaw ±10°) move the whole rig - base frame, accessories, monitor stand and
  RS hardware - through the real actuator strokes; two spacing sliders move the four
  vertical actuators, pucks and slick rings over the D beams (684-826 mm left-right ×
  1020-1100 mm front-rear).  When an actuator reaches its stroke the conflicting sliders
  are pulled back toward centre.  Pose presets keep the current spacing.
- Use the **presets** (Pro Rig - black, Elite Rig - green / yellow, Base only, Everything,
  Pro Rig on RS ULTIMATE Gen 2, full lean back (8.4°), heave up (+75 mm), yaw right (10°),
  spacing wide 826 × 1100 mm, spacing narrow 684 × 1020 mm) and the **Explode** slider
  for a lifted view. Drag to orbit, scroll to zoom, PNG export.

The RS ULTIMATE under-rig model is a best-effort reference blockout vendored from the
standalone sibling repo `../rs-ultimate` at commit `7986ca1` into `src/rs_ultimate/`.
All seven actuators are the same two-piece RS unit (cylinder assembly + piston rod with
conical foot); the kit is 53 mechanical solids (electronics not included), mounted with
the RS origin at TK frame (290, 725, -300) so the cockpit base frame sits at RS Z 300 mm
(130 mm above the E rails, clamped along the vertical actuator bodies).  In the viewer the
vertical cylinder assemblies rise/tilt with the rig while their piston rods stay in the
pucks and tilt with the cylinders; the TL and Surge bodies pivot about their motor-end
trunnions while their rods follow the upper clevises; the Slick Pod and pivot bridge
follow sway and yaw but stay on the B crossmember in surge.  The motion logic lives in
`tools/motion.js` (adapted from `rs-ultimate` @ `7986ca1`: RS model transforms are
conjugated by the RS origin offset; the whole TK rig is in the `rig` group).

The viewer assets are `viewer.json`, `models/tk-racing-pro-black.glb` and
`models/tk-racing-elite-green-yellow.glb`. Regenerate them with:

```powershell
uv run python tools/generate_viewer_models.py
python ../hardware-viewer/tools/build_viewer.py viewer.json
```

## What is in the rig

| Part key | Qty | Envelope (mm) | Volume each (mm³) | Where it goes |
|---|---:|---|---:|---|
| `extrusion-40120-1450` | 2 | 40 x 120 x 1450 | 2,694,659.11 | Left and right base-frame side rails |
| `extrusion-40120-500` | 3 | 40 x 120 x 500 | 929,192.80 | Front, middle and rear frame crossmembers |
| `extrusion-4040-580` | 2 | 40 x 40 x 580 | 386,299.18 | Crossbars under the wheel deck (Y = 1110, 1430) |
| `plate-side` | 2 | 360 x 160 x 10 | 217,661.19 | Left and right wheel-deck side plates |
| `plate-top` | 1 | 600 x 360 x 10 | 1,924,564.60 | Wheel-deck top plate |

Total assembly volume: **11,309,381.96 mm³** (10 solids).

- **Base frame** - two 1450 mm `40120` side rails (X = 0..40 and 540..580) tied by three
  500 mm `40120` crossmembers at Y = 0..40, 450..490 and 1410..1450. Overall frame
  580 x 1450 x 120 mm.
- **Wheel deck** - two 10 mm `plate-side` plates outside the rails (X = -10..0 and
  580..590, Y = 1090..1450, Z = 0..160), one 10 mm `plate-top` on top (600 x 360 mm at
  Z = 160..170), and two true 40 x 40 `4040` crossbars under it at Y = 1110 and 1430,
  Z = 120..160, filling the gap between the frame top and the top plate exactly.
  The left and right side plates are the same part (not mirrored).
- No fasteners, brackets or T-nuts are modelled, matching the Fusion capture.

The capture's two transducer mounting plates (one horizontal inside the deck, one vertical
on the left rail) are **not** part of the rig and were removed. The chassis plates are the
two `plate-side` plates and the single `plate-top` plate (3 bodies, 2 unique designs).

## Reusable extrusion profiles

[`profiles.py`](src/tk_racing_pro/profiles.py) provides three 40-series T-slot profiles with
any cut length:

```python
from tk_racing_pro.profiles import profile_4040, profile_4080, profile_40120

leg   = profile_4040(580)     # 38.693 mm square section, 580 mm long
beam  = profile_4080(1000)    # 80 x 40 mm, 1000 mm long
rail  = profile_40120(1450)   # 120 x 40 mm, 1450 mm long
```

Every builder returns one build123d `Part` whose cross-section lies in XY with its lower
left corner at the origin and whose length runs along +Z from `0` to `length_mm`.
`extrude_profile(name, length_mm)` is the generic entry point; `section_face(name)` returns
the cached 2-D cross-section.

| Profile | Section (mm) | Slots | Section area (mm²) | Used in rig |
|---|---|---:|---:|---|
| `4040` | 40 x 40 | 4 | 666.033071 | Yes - 2 deck crossbars |
| `4080` | 80 x 40 | 6 | 1,262.264889 | No - spare member for extensions |
| `40120` | 120 x 40 | 8 | 1,858.385596 | Yes - 2 rails + 3 crossmembers |

All three are members of the same 40-series family: the 4040, 4080 and 40120 are the
1-, 2- and 3-module sections (slots every 40 mm, 2° drop-lock faces). The 1- and 2-module
sections and the 3-module section are profiled as separate data blocks in
[`profile_sections.py`](src/tk_racing_pro/profile_sections.py) and extruded by code.

### 4040 scale correction (why the model deviates from the Fusion capture here)

The Fusion capture imported the McMaster-Carr 4040 T-slot framing model at **96.731 %
scale**: its crossbar section measures 38.6926 mm across (every feature scaled, including
the T-slot throat at 7.862 mm instead of 8.128 mm). That left a 0.654 mm gap above and
below each deck crossbar. This reference model **corrects that scale error**: the 4040
builder is the true **40 x 40 mm** member of the same 40-series family, so the 580 mm
crossbars run from Z = 120 to Z = 160 and meet the frame top and the deck top plate flush.
Their length (580 mm) and centre (Y = 1110 / 1430, Z = 140) are unchanged from the capture.

The other eight chassis bodies (rails, crossmembers, side plates, top plate) match the
capture 1:1; the untouched Fusion STEP stays in `reference/fusion-v1.0/` and the tests
document the removed mount plates and the two corrected crossbars explicitly.

- The base-frame rails are **40 x 120** (eight open T-slots, three 40 mm modules), not 4080.
  The capture contains no 4080 body at all; the `4080` builder is provided for accessories
  and extensions.

## Plates

[`plates.py`](src/tk_racing_pro/plates.py) builds each unique plate in local coordinates
(outline in XY from the origin, thickness along +Z):

- `build_side_plate()` - 10 mm wheel-deck side plate, 360 x 160 mm envelope. Flat top band
  above Z = 120, a rounded R12.5 lobe hanging below it, a 65° tangent exit back to the
  shoulder, a 60° rear diagonal tangent to the R20 heel, 6 top horizontal slots (30 mm
  overall), one 30 mm vertical slot, one 50 mm vertical slot and 4 x Ø10 holes. 2 off.
- `build_top_plate()` - 10 mm wheel-deck top plate, 600 x 360 mm with 12 slots (four rows
  of two 230 mm horizontal slots, two 130 mm vertical slots per side) and 4 x Ø8 corner
  holes. 1 off.

## Accessories, colourways and product research

[`docs/PRODUCT_RESEARCH.md`](docs/PRODUCT_RESEARCH.md) collects the original
Micro Center / TK Racing product research behind the rig: the black **Pro Rig**
(642626), the green-and-yellow **Elite Rig** (642625), both sets of old product
photos, dimension drawings and the full TK Racing accessory catalog with archived
page and photo links.  Vendor photos are linked, not redistributed; local working
copies live in the ignored `reference/product-photos/` folder.

[`accessories.py`](src/tk_racing_pro/accessories.py) turns the visible accessories
into approximate parametric blockouts (clearly marked *not for fabrication*):

| Builder | Accessory / superstructure | Published dims used |
|---|---|---|
| `build_keyboard_tray()` | Keyboard Tray (682566), green or black | flat 573 x 189 x 4 tray with corner clamp ear + clamp block (overall 619 x 189 x 98); mounted at Z 480 on a 4040 post on the right side arm |
| `build_mouse_tray()` | Mouse Tray (682569), black or green | 300 mm width |
| `build_cup_holder()` | Cup Holder (682567) | estimated O90 x 120 mm, 3-hole tab |
| `build_phone_holder()` | Phone Holder (682568) | estimated 150 x 85 mm |
| `build_wheel_mount_plate()` | Pro Rig wheel mount plate | pixel-measured 580 x 160 mm, 210 mm top, 90 mm shoulder, Ø110 bore |
| `build_bottom_mount_wheel_deck()` | Bottom Mount Wheel Deck (682571) | estimated 440 x 140 mm plate |
| `build_monitor_stand()` | Elite Rig triple monitor stand (all 4080) | feet 2 x 4080 x 850 centred under the uprights, 1410 outer span; uprights 80 x 40 x 1210 on the feet (top 1250), 1250 clear between them; middle 4080 x 1250 spanning between the uprights at Z 1020..1100; centre 220 x 220 VESA plate on the beam's rear face; two tapered clamp plates traced from the plan drawing (150 wide at the beam, pivot corner 130 behind the beam, 55 outboard) - left plate on TOP (Z 1100..1106), right plate on BOTTOM (Z 1014..1020) - each clamped with 4 x 90 deg brackets at 100 mm centres; two 4080 x 580 arms, inboard end 95 mm behind the pivot corner, swung 20 deg outboard of straight back (110 deg plan angle), pivot bolts at the plate corners; outer 220 x 220 VESA 100/200 plates parallel to the arms on the driver side, centred 285 mm from the arm inboard end; envelope 1829 x 1038 x 1250 (1410 at the feet) |
| `build_uprights()` | Pro Rig uprights (pair) | 2 x 4080 x 760, rear face 570 mm from rear, overall width 660 mm |
| `build_side_arm()` | Side mount / wheel mount support | 4080 x 600 beam at Z centre 313 + 4040 x 153 leg + top plate |
| `build_seat_rails()` | Seat bracket rails + brackets | 2 x 4040 x 500 rails on the base crossmembers at Z 120..160 (X 40..80, 500..540), 3 silver 90 deg brackets per rail (rear and both sides of the middle crossmember); `include_handle=True` adds the pull handle |
| `build_seat_pull_handle()` | Seat pull handle (black steel on Elite) | pivot blocks on the rail inner faces at Y 432, Z 202; 12 mm U handle sticking 116 mm forward at Z 204 (arms to Y 530, chamfered corners, crossbar at Y 544, top Z 210); viewer shows it black in the `seat_sliders` node |
| `build_seat_sliders()` | Seat Slider (681983), as fitted in the Elite photos | 2 telescoping black tracks on the seat rails: 44 x 370 lower channel (Z 160..172) + 34 x 330 upper slide (Z 172..182); one slim V-shaped release bar links both sliders' front ends (X 82..498, Y 416 bowing to 472, at track level Z ~ 164..168) |
| `build_pc_shelf()` | Computer Shelf (682572) | 600 x 288 mm slotted plate on two arms |

`ACCESSORY_CATALOG` and `RIG_COLORWAYS` (Pro black vs Elite green/yellow) feed the
interactive viewer (`viewer.json` + `models/*.glb` + `docs/index.html`), which has
per-node show/hide toggles.  Accessory and superstructure STEP exports go to
`exports/accessories/`.

Remaining photo-only accessories (Pista/Corsa/Varano seats, seat brackets, flight-sim mounts,
triple monitor mount) are listed in the research doc as next modeling candidates; the
superstructure and accessory blockouts above are still approximate and need real-part
measurement before any fabrication use.

## Fidelity against the Fusion capture

`reference/fusion-v1.0/Sim Rig.step` is the untouched Fusion 360 export of the capture. The
test suite imports it and compares the ten-body chassis against the capture
(`tests/test_reference.py`):

| Check | Result |
|---|---|
| Bodies matched 1:1 (volume, area, bounding box) | 8 / 10 (reference bodies 1-5, 7-9) |
| Transducer mount plates (reference bodies 0, 6) | Removed from the rig by request; 10 bodies instead of 12 |
| 4040 deck crossbars (reference bodies 10, 11) | Intentionally corrected from the capture's 38.6926 mm scaled section to true 40 x 40 mm; same length and centre, Z now 120..160 (fills the deck gap) |
| Matched-body volume deviation | ≤ 2.1e-7 relative (worst: `plate-side`, 0.045 mm³); rails and top plate ≤ 1e-11 |
| Matched-body surface area deviation | ≤ 1.5e-7 relative |
| Matched-body bounding-box deviation | 0.0001 mm (the capture's own CAD rounding) |
| Face counts | Exact on the eight matched bodies except `plate-side` (47 vs 48): Fusion keeps a redundant collinear split on its right edge |

Run the comparison yourself:

```powershell
uv run pytest -q
```

## Quick start

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+ (3.13 recommended).

```powershell
uv sync
uv run pytest -q
uv run python -m tk_racing_pro.export
```

`exports/` is committed: the `CAD` workflow reruns the export and fails if the committed
STEP or JSON files are stale.

```python
from tk_racing_pro import build_assembly, build_instances, profile_4040

rig = build_assembly()             # 12-solid Compound in the Fusion reference frame
bodies = build_instances()         # placed bodies with names and part keys
spare = profile_4040(1234.5)       # any length, local frame
```

The assembly frame matches the Fusion capture: +X across the rig, +Y from the pedal end to
the wheel-deck end, +Z up, origin at the front-left-bottom corner of the base frame.

## Exports

| File | What it is |
|---|---|
| `exports/tk-racing-pro.step` | Complete 12-body rig assembly |
| `exports/parts/<part-key>.step` | One STEP per unique part (six files) |
| `exports/accessories/<key>.step` | Approximate accessory and superstructure blockouts |
| `exports/tk-racing-pro-viewer.html` | Self-contained interactive 3D viewer (same as `docs/index.html`) |
| `exports/metrics.json` | Volume, area, bounding box and solid count for the assembly, parts and accessories |
| `exports/bom.json` | Bill of materials with quantities and materials |

## Repository layout

| Path | What it is |
|---|---|
| `src/tk_racing_pro/params.py` | Every dimension as data: profiles, plates, layout, BOM materials |
| `src/tk_racing_pro/profiles.py` | Reusable 4040 / 4080 / 40120 extrusion builders |
| `src/tk_racing_pro/profile_sections.py` | Measured 2-D cross-sections of the vendor profiles |
| `src/tk_racing_pro/plates.py` | The three aluminium plate builders |
| `src/tk_racing_pro/accessories.py` | Approximate accessory + superstructure models, catalog and colourways |
| `src/tk_racing_pro/model.py` | Placement of the ten chassis bodies + BOM |
| `src/rs_ultimate/` | Vendored first-party RS ULTIMATE Gen 2 reference CAD package (`../rs-ultimate` @ `7986ca1`) used by the viewer generator |
| `src/tk_racing_pro/export.py` | Regenerates `exports/` (STEP, metrics, BOM) |
| `tools/generate_viewer_models.py` | Builds `models/tk-racing-*.glb` from build123d for the viewer (45 nodes: 15 rig + 30 RS motion-grouped) |
| `tools/motion.js` | 6-DOF + actuator-spacing motion driver adapted from `rs-ultimate` @ `7986ca1` to the TK Racing Pro frame |
| `viewer.json` | Shared hardware-viewer manifest (controls, layers, presets, motion sliders, explode) |
| `models/` | Colourway GLB assets for the viewer |
| `docs/index.html` | Built self-contained viewer page (GitHub Pages artifact) |
| `.github/workflows/pages.yml` | Calls the reusable hardware-viewer Pages workflow |
| `tests/` | Profile, plate, assembly and 1:1 reference regression tests |
| `reference/fusion-v1.0/Sim Rig.step` | Untouched Fusion 360 capture (verification fixture only) |
| `docs/PRODUCT_RESEARCH.md` | Original TK Racing product/accessory research and photo links |
| `docs/images/` | Rendered views of the generated assembly |
| `reference/product-photos/` | Local copies of vendor reference photos (gitignored, not redistributed) |
| `exports/` | Generated deliverables |

## Customising and reuse

- Change a dimension: edit the matching dataclass in
  [`params.py`](src/tk_racing_pro/params.py), then run
  `uv run python -m tk_racing_pro.export` and commit the regenerated `exports/`.
- Call a profile or plate builder directly, e.g. `profile_4080(750)` or
  `build_side_plate(SidePlateParams(thickness_mm=12.0))`.
- Downstream product repositories (such as `sim-rig`) should treat this repository as the
  baseline reference and record which tag/commit they are based on.

## Licensing

Mixed-license repository following Fortney Manufacturing LLC policy:

- Original CAD reconstruction and outputs (`exports/`, geometry source `profile_sections.py`,
  `profiles.py`, `plates.py`, `model.py`, `params.py`, `reference/`): **CERN-OHL-S-2.0**
  (`LICENSE`, `LICENSES/CERN-OHL-S-2.0.txt`). The underlying TK Racing Pro design is not
  owned by Fortney Manufacturing LLC; see [`NOTICE`](NOTICE) and
  [`COMMERCIAL_LICENSING.md`](COMMERCIAL_LICENSING.md).
- Python software (`export.py`, tests, workflows): **GPL-3.0-only**
  (`LICENSES/GPL-3.0-only.txt`)
- Documentation (`README.md`, policy documents, rendered images): **CC-BY-SA-4.0**
  (`LICENSES/CC-BY-SA-4.0.txt`)

See [`NOTICE`](NOTICE), [`TRADEMARKS.md`](TRADEMARKS.md),
[`GOVERNANCE.md`](GOVERNANCE.md), [`CONTRIBUTING.md`](CONTRIBUTING.md),
[`SECURITY.md`](SECURITY.md) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
