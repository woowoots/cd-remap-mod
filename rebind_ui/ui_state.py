"""UI state contracts and section construction."""

from collections import defaultdict
from typing import TypedDict

from rebind_core.rule_catalog import BINDINGS, DEFAULTS
from rebind_core.types import ValidationType
from rebind_core.ui_sections import (
    HOUSING_UI_SUBGROUPS,
    MINIGAME_UI_SUBGROUPS,
    UI_BINDING_REFERENCES,
    UI_MINIGAME_SECTIONS,
    UI_SECTION_DESCRIPTIONS,
    UI_SECTION_HOUSING,
    UI_SECTION_MINIGAMES,
)


class BindingField(TypedDict):
    field: str
    label: str
    default: str
    validation: str
    fixed_key: str
    linked_to: str
    link_section: str
    group: str
    group_description: str
    reference_to: str
    alternative_group: str


class BindingSection(TypedDict):
    title: str
    description: str
    fields: list[BindingField]


class AvailableKeyState(TypedDict):
    keys: list[str]
    rows: list[str]
    notice: str
    fallback: bool


class InitialUIState(TypedDict):
    sections: list[BindingSection]
    values: dict[str, str]
    inputmap_path: str
    inputmap_common_path: str
    output_dir: str
    available: AvailableKeyState


def build_sections() -> list[BindingSection]:
    grouped_specs: dict[str, list[BindingField]] = defaultdict(list)
    groups_by_section = {
        section: {
            field: title for title, fields in groups.items() for field in fields
        }
        for section, groups in (
            (UI_SECTION_HOUSING, HOUSING_UI_SUBGROUPS),
            (UI_SECTION_MINIGAMES, MINIGAME_UI_SUBGROUPS),
        )
    }
    for spec in BINDINGS:
        display_section = (
            UI_SECTION_MINIGAMES
            if spec.ui_section in UI_MINIGAME_SECTIONS
            else spec.ui_section
        )
        group = groups_by_section[display_section][spec.setting_id] if display_section in groups_by_section else ""
        grouped_specs[display_section].append(
            {
                "field": spec.setting_id,
                "label": spec.ui_label,
                "default": DEFAULTS[spec.setting_id],
                "validation": spec.validation.value,
                "fixed_key": spec.fixed_key,
                "linked_to": spec.linked_setting_id,
                "link_section": spec.ui_section,
                "group": group,
                "group_description": (
                    UI_SECTION_DESCRIPTIONS.get(spec.ui_section, "")
                    if spec.ui_section in UI_MINIGAME_SECTIONS else ""
                ),
                "reference_to": "",
                "alternative_group": spec.alternative_group,
            }
        )

    for title, references in UI_BINDING_REFERENCES.items():
        for field, label, source in references:
            reference: BindingField = {
                "field": field,
                "label": label,
                "default": DEFAULTS[source],
                "validation": ValidationType.ALLOWED_KEY.value,
                "fixed_key": "",
                "linked_to": "",
                "link_section": "",
                "group": groups_by_section[UI_SECTION_MINIGAMES][field],
                "group_description": UI_SECTION_DESCRIPTIONS.get(title, ""),
                "reference_to": source,
                "alternative_group": "",
            }
            grouped_specs[UI_SECTION_MINIGAMES].append(reference)

    for section, groups in groups_by_section.items():
        order = {field: index for index, field in enumerate(groups)}
        grouped_specs[section].sort(key=lambda field: order[field["field"]])
    return [
        {
            "title": title,
            "description": UI_SECTION_DESCRIPTIONS.get(title, ""),
            "fields": fields,
        }
        for title, fields in grouped_specs.items()
    ]
