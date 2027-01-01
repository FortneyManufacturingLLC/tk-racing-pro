# SPDX-License-Identifier: GPL-3.0-only
"""Checks for the reference accessory blockout models."""
from __future__ import annotations

import pytest

from tk_racing_pro import accessories as acc


def test_catalog_covers_every_modelled_accessory() -> None:
    keys = [spec.key for spec in acc.ACCESSORY_CATALOG]
    assert len(keys) == len(set(keys))
    modelled = {spec.key for spec in acc.ACCESSORY_CATALOG if spec.status == "modelled (approx)"}
    assert modelled == set(acc.build_accessories())


@pytest.mark.parametrize("key", sorted(acc.build_accessories()))
def test_accessory_builds_valid_geometry(key: str) -> None:
    builders = {
        "keyboard-tray": acc.build_keyboard_tray,
        "mouse-tray": acc.build_mouse_tray,
        "cup-holder": acc.build_cup_holder,
        "phone-holder": acc.build_phone_holder,
        "wheel-mount": acc.build_wheel_mount_plate,
        "bottom-mount-wheel-deck": acc.build_bottom_mount_wheel_deck,
        "monitor-stand": acc.build_monitor_stand,
        "uprights": acc.build_uprights,
        "side-arm": acc.build_side_arm,
        "seat-rails": acc.build_seat_rails,
        "seat-slider": acc.build_seat_sliders,
        "pc-shelf": acc.build_pc_shelf,
    }
    shape = builders[key]()
    assert shape.is_valid
    assert len(shape.solids()) >= 1
    bb = shape.bounding_box()
    assert bb.size.X > 50 and bb.size.Y > 50 and bb.size.Z > 1


def test_published_envelope_sizes() -> None:
    tray = acc.build_keyboard_tray().bounding_box()
    assert tray.size.X == pytest.approx(619.0, abs=1.0)  # 573 tray + bracket flange
    assert tray.size.Y == pytest.approx(189.0, abs=1e-3)
    stand = acc.build_monitor_stand().bounding_box()
    # 1410 outer faces of the feet, 1829 across the swung arms, 1038 deep (feet + arms), 1250 tall
    assert (stand.size.X, stand.size.Y, stand.size.Z) == pytest.approx(
        (1829.35, 1037.59, 1250.0), abs=0.6
    )
    # Rear seat hardware: 4040 rails on the crossmembers with brackets out to the
    # base rails (X = 6..574), handle top at Z = 272, sliders on top of the rails.
    rails = acc.build_seat_rails().bounding_box()
    assert (rails.min.X, rails.max.X, rails.min.Y, rails.max.Y, rails.min.Z, rails.max.Z) == pytest.approx(
        (6.0, 574.0, 0.0, 519.0, 120.0, 272.0), abs=0.6
    )
    sliders = acc.build_seat_sliders().bounding_box()
    assert (sliders.min.Y, sliders.max.Y, sliders.min.Z, sliders.max.Z) == pytest.approx(
        (65.0, 476.5, 159.5, 182.0), abs=0.6
    )


def test_colorways_and_photo_links() -> None:
    assert set(acc.RIG_COLORWAYS) == {"pro-black", "elite-green-yellow"}
    assert acc.pro_rig_image_url(4).endswith("/642626_328385_04_front_zoom.jpg")
    assert acc.elite_rig_image_url(8).endswith("/642625_328393_08_front_zoom.jpg")
    assert acc.pro_rig_image_url(1).startswith(acc.CDN_BASE)
