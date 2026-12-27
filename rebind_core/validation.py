
import math

from .rule_catalog import (
    BINDINGS,
    KEY_UNIQUENESS_GROUP_MENU_ACTION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION,
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2,
    KEY_UNIQUENESS_GROUP_MOVEMENT,
    KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
)
from .types import ValidationType

_KEY_UNIQUENESS_MESSAGES: dict[str, str] = {
    KEY_UNIQUENESS_GROUP_MOVEMENT: (
        "The movement key '{val}' is used for both '{other}' and '{field}'. "
        "Movement keys must be unique."
    ),
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION: (
        "The menu navigation key '{val}' is used for both '{other}' and '{field}'. "
        "Menu navigation keys (left/right) must be unique."
    ),
    KEY_UNIQUENESS_GROUP_MENU_NAVIGATION_2: (
        "The menu navigation 2 key '{val}' is used for both '{other}' and '{field}'. "
        "Menu navigation 2 keys (left2/right2) must be unique."
    ),
    KEY_UNIQUENESS_GROUP_MENU_ACTION: (
        "The menu action key '{val}' is used for both '{other}' and '{field}'. "
        "Menu action slots must be unique."
    ),
}
_DEFAULT_KEY_UNIQUENESS_MESSAGE = (
    "The key '{val}' is used for both '{other}' and '{field}'. These fields must be unique."
)


def validate_values(values: dict[str, str], available_keys: list[str]) -> tuple[bool, str]:
    alternatives: dict[str, list[str]] = {}
    for spec in BINDINGS:
        if spec.field not in values or (
            not values[spec.field].strip() and not spec.alternative_group
        ):
            return False, f"Please fill in '{spec.field}'."
        if spec.alternative_group:
            alternatives.setdefault(spec.alternative_group, []).append(values[spec.field].strip())

    for group, keys in alternatives.items():
        if not any(keys):
            return False, f"'{group}' requires at least one key."

    allowed = set(available_keys)
    key_tokens: dict[str, list[str]] = {}
    for spec in BINDINGS:
        val = values[spec.field]
        if spec.alternative_group and not val.strip():
            key_tokens[spec.field] = []
            continue
        if spec.validation == ValidationType.NON_NEGATIVE_FLOAT:
            try:
                n = float(val.strip())
            except ValueError:
                return False, f"'{spec.ui_label}' must be a number in seconds (e.g. 0, 0.2)."
            if not math.isfinite(n):
                return False, f"'{spec.ui_label}' must be a finite number in seconds."
            if n < 0:
                return False, f"'{spec.ui_label}' cannot be negative."
            continue

        rule_allowed = allowed.union(spec.extra_allowed_keys)
        tokens = val.split() if spec.validation == ValidationType.KEY_COMBO else [val]
        key_tokens[spec.field] = tokens
        if spec.validation == ValidationType.KEY_COMBO:
            if len(tokens) != 2 or len(set(tokens)) != 2:
                return False, f"'{spec.ui_label}' requires two different keys."
        invalid = next((token for token in tokens if token not in rule_allowed), None)
        if invalid is not None:
            return False, (
                f"'{invalid}' is not in AllowCustomizeInputKey for '{spec.field}'.\n"
                "Pick a key from the 'Usable keyboard keys' list."
            )

    group_fields: dict[str, list[tuple[str, str]]] = {}
    for spec in BINDINGS:
        if not spec.key_uniqueness_group:
            continue
        group_fields.setdefault(spec.key_uniqueness_group, []).append((spec.field, values[spec.field]))

    for group, fields in group_fields.items():
        seen: dict[str, str] = {}
        for field, val in fields:
            if val in seen:
                template = _KEY_UNIQUENESS_MESSAGES.get(group, _DEFAULT_KEY_UNIQUENESS_MESSAGE)
                return False, template.format(val=val, other=seen[val], field=field)
            seen[val] = field

    for spec in BINDINGS:
        for group in spec.disjoint_from_key_groups:
            for other, _ in group_fields.get(group, []):
                if other == spec.field:
                    continue
                other_tokens = key_tokens.get(other, [])
                for token in key_tokens.get(spec.field, []):
                    if token in other_tokens:
                        if group == KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH:
                            return False, (
                                f"The key '{token}' is used for both '{spec.ui_label}' and 'Launch'. "
                                "Launch must differ from the other Pinball / Claw controls."
                            )
                        return False, (
                            f"The key '{token}' is used for both '{spec.field}' and '{other}'. "
                            f"'{spec.field}' must not overlap with group '{group}'."
                        )

    return True, ""