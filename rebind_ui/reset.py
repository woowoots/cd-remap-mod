from collections.abc import Collection

from rebind_core.rule_catalog import BINDINGS, DEFAULTS


def default_layout_values(combo_fields: Collection[str]) -> dict[str, str | list[str]]:
    return {
        field: value.split() if field in combo_fields else value
        for field, value in DEFAULTS.items()
    }


def category_default_values(
    fields: tuple[str, ...], linked_sections: Collection[str]
) -> dict[str, str]:
    specs = {spec.setting_id: spec for spec in BINDINGS}
    return {
        field: DEFAULTS[field]
        for field in fields
        if not (specs[field].linked_setting_id and specs[field].ui_section in linked_sections)
    }
