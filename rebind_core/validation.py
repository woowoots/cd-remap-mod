from .models import KEY_RULE_SPECS, ValidationType

# User-facing message template per `RuleSpec.unique_group`. Each group is
# validated independently, so a collision in one group never blocks a value
# also used in a different group.
_UNIQUE_GROUP_MESSAGES: dict[str, str] = {
    "movement": (
        "The movement key '{val}' is used for both '{other}' and '{field}'. "
        "Movement directions must be unique."
    ),
    "menu_nav": (
        "The menu navigation key '{val}' is used for both '{other}' and '{field}'. "
        "Menu navigation keys (left/right and left2/right2) must be unique."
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

    seen_by_group: dict[str, dict[str, str]] = {}
    for spec in KEY_RULE_SPECS:
        if not spec.unique_group:
            continue
        group_seen = seen_by_group.setdefault(spec.unique_group, {})
        val = values[spec.field]
        if val in group_seen:
            template = _UNIQUE_GROUP_MESSAGES.get(spec.unique_group, _DEFAULT_UNIQUE_GROUP_MESSAGE)
            return False, template.format(val=val, other=group_seen[val], field=spec.field)
        group_seen[val] = spec.field

    return True, ""
