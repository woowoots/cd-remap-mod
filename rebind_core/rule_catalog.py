"""Canonical ordered binding registry."""

from ._catalog_common import (
    ALLOW_CUSTOMIZE_DEFAULTS,
    KEY_UNIQUENESS_GROUP_ARM_WRESTLING,
    KEY_UNIQUENESS_GROUP_CARDS,
    KEY_UNIQUENESS_GROUP_MENU_ACTION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
    KEY_UNIQUENESS_GROUP_MILKING_COW,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    KEY_UNIQUENESS_GROUP_PHOTO_MODE,
    KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
)
from .catalog_base import CORE_BINDINGS
from .catalog_trader import TRADER_BINDINGS
from .catalog_barber import BARBER_BINDINGS
from .catalog_photo_mode import PHOTO_MODE_BINDINGS
from .catalog_remote_control import REMOTE_CONTROL_BINDINGS
from .catalog_housing import HOUSING_BINDINGS
from .catalog_minigames import MINIGAME_BINDINGS
from .types import RebindDefinition

# Section order follows the UI; core remaps precede context-specific bindings.
BINDINGS: tuple[RebindDefinition, ...] = (
    *CORE_BINDINGS,
    *REMOTE_CONTROL_BINDINGS,
    *MINIGAME_BINDINGS,
    *BARBER_BINDINGS,
    *HOUSING_BINDINGS,
    *TRADER_BINDINGS,
    *PHOTO_MODE_BINDINGS,
)

DEFAULTS: dict[str, str] = {binding.setting_id: binding.default_value for binding in BINDINGS}
__all__ = [
    "ALLOW_CUSTOMIZE_DEFAULTS",
    "BINDINGS",
    "DEFAULTS",
    "KEY_UNIQUENESS_GROUP_ARM_WRESTLING",
    "KEY_UNIQUENESS_GROUP_CARDS",
    "KEY_UNIQUENESS_GROUP_MENU_ACTION",
    "KEY_UNIQUENESS_GROUP_MENU_NAVIGATION",
    "KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2",
    "KEY_UNIQUENESS_GROUP_MILKING_COW",
    "KEY_UNIQUENESS_GROUP_MOVEMENT",
    "KEY_UNIQUENESS_GROUP_PHOTO_MODE",
]
