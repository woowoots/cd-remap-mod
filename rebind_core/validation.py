from .models import KEY_RULE_SPECS, ValidationType, GROUP_POLICIES, GroupPolicy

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

        if spec.validation == ValidationType.ALLOWED_KEY and val not in allowed:
            return False, (
                f"'{val}' is not in AllowCustomizeInputKey for '{spec.field}'.\n"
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

    group_names = list(group_fields)
    for i, g1 in enumerate(group_names):
        for g2 in group_names[i + 1:]:
            g1_isolated = GROUP_POLICIES.get(g1) == GroupPolicy.ISOLATED
            g2_isolated = GROUP_POLICIES.get(g2) == GroupPolicy.ISOLATED
            if not (g1_isolated or g2_isolated):
                continue  # both OPEN -> overlap allowed
            for f1, v1 in group_fields[g1]:
                for f2, v2 in group_fields[g2]:
                    if v1 == v2:
                        return False, (
                            f"The key '{v1}' is used for both '{f1}' and '{f2}'. "
                            f"Keys from '{g1}' and '{g2}' must not overlap."
                        )

    return True, ""