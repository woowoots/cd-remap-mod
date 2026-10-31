
from .models import ALL_GROUPS, KEY_RULE_SPECS, ValidationType

_UNIQUE_GROUP_MESSAGES: dict[str, str] = {
    "movement": (
        "The movement key '{val}' is used for both '{other}' and '{field}'. "
        "Movement keys must be unique."
    ),
    "menu_nav": (
        "The menu navigation key '{val}' is used for both '{other}' and '{field}'. "
        "Menu navigation keys (left/right) must be unique."
    ),
    "menu_nav2": (
        "The menu navigation 2 key '{val}' is used for both '{other}' and '{field}'. "
        "Menu navigation 2 keys (left2/right2) must be unique."
    ),
    "menu_action": (
        "The menu action key '{val}' is used for both '{other}' and '{field}'. "
        "Menu action slots must be unique."
    ),
    "roll_evade": (
        "The roll/evade key '{val}' is used for both '{other}' and '{field}'. "
        "Roll/Evade keys must be unique."
    ),
}
_DEFAULT_UNIQUE_GROUP_MESSAGE = (
    "The key '{val}' is used for both '{other}' and '{field}'. These fields must be unique."
)


def validate_values(values: dict[str, str], available_keys: list[str]) -> tuple[bool, str]:
    for spec in KEY_RULE_SPECS:
        if not values.get(spec.field, ""):
            return False, f"Please fill in '{spec.field}'."

    allowed = set(available_keys)
    key_tokens: dict[str, list[str]] = {}
    for spec in KEY_RULE_SPECS:
        val = values[spec.field]
        if spec.validation == ValidationType.NON_NEGATIVE_FLOAT:
            try:
                n = float(val.strip())
            except ValueError:
                return False, f"'{spec.ui_label}' must be a number in seconds (e.g. 0, 0.2)."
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
    for spec in KEY_RULE_SPECS:
        if not spec.unique_group:
            continue
        group_fields.setdefault(spec.unique_group, []).append((spec.field, values[spec.field]))

    for group, fields in group_fields.items():
        seen: dict[str, str] = {}
        for field, val in fields:
            if val in seen:
                template = _UNIQUE_GROUP_MESSAGES.get(group, _DEFAULT_UNIQUE_GROUP_MESSAGE)
                return False, template.format(val=val, other=seen[val], field=field)
            seen[val] = field

    for spec in KEY_RULE_SPECS:
        groups = (
            tuple(group for group in group_fields if group != spec.unique_group)
            if spec.isolated_from_groups == ALL_GROUPS else spec.isolated_from_groups
        )
        for group in groups:
            for other, _ in group_fields.get(group, []):
                if other == spec.field:
                    continue
                other_tokens = key_tokens.get(other, [])
                for token in key_tokens.get(spec.field, []):
                    if token in other_tokens:
                        return False, (
                            f"The key '{token}' is used for both '{spec.field}' and '{other}'. "
                            f"'{spec.field}' must not overlap with group '{group}'."
                        )

    return True, ""