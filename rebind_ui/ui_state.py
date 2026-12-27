"""Dictionary-shaped UI state shared by the service and its consumers."""

from typing import TypedDict


class BindingField(TypedDict):
    field: str
    label: str
    default: str
    validation: str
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
