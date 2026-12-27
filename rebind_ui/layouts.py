"""Persistence and migration for saved layouts and session snapshots."""

import json

from PySide6.QtCore import QIODevice, QSaveFile

from rebind_core.rule_catalog import BINDINGS, DEFAULTS
from rebind_core.types import ValidationType


LAYOUT_VERSION = 2

REMOVED_GIMMICK_FIELDS = frozenset({
    "gimmick_a", "gimmick_b", "gimmick_x", "gimmick_y",
    "gimmick_left", "gimmick_right", "gimmick_aim", "gimmick_camera",
})
REMOVED_BINDING_FIELDS = REMOVED_GIMMICK_FIELDS | {
    "housing_fill_path", "interaction_rt", "fishing_end", "milking_end",
    "photo_fov_up", "photo_fov_down", "photo_previous_option", "photo_next_option",
}
REMOVED_GIMMICK_SECTION = "Gimmicks / interactive mechanics"


def save_layout(
    path: str, bindings: dict[str, str | list[str]], links: dict[str, bool]
) -> None:
    contents = json.dumps(
        {"version": LAYOUT_VERSION, "bindings": bindings, "linked_categories": links},
        ensure_ascii=False, indent=2,
    ).encode("utf-8")
    output = QSaveFile(path)
    if not output.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())
    if output.write(contents) != len(contents):
        message = output.errorString()
        output.cancelWriting()
        raise OSError(message)
    if not output.commit():
        raise OSError(output.errorString())


def load_layout(
    path: str
) -> tuple[dict[str, str | list[str]], dict[str, bool], int, bool, int]:
    with open(path, "r", encoding="utf-8") as layout_file:
        data = json.load(layout_file)
    if not isinstance(data, dict) or set(data) != {"version", "bindings", "linked_categories"}:
        raise ValueError("This is not a valid key layout file.")
    if type(data["version"]) is not int or data["version"] != LAYOUT_VERSION:
        raise ValueError(f"Unsupported layout version: {data['version']!r}.")
    saved_bindings = data["bindings"]
    saved_links = data["linked_categories"]
    if not isinstance(saved_bindings, dict) or not isinstance(saved_links, dict):
        raise ValueError("Layout bindings and linked categories must be objects.")
    if isinstance(saved_bindings.get("remote_precision"), list):
        precision = saved_bindings["remote_precision"]
        if (
            len(precision) != 2 or not all(isinstance(key, str) for key in precision)
            or "remote_precision_key2" in saved_bindings
        ):
            raise ValueError("The saved remote precision keys are invalid.")
        saved_bindings = {
            **saved_bindings,
            "remote_precision": precision[0],
            "remote_precision_key2": precision[1],
        }
    specs = {spec.setting_id: spec for spec in BINDINGS}
    link_sections = {spec.ui_section for spec in BINDINGS if spec.linked_setting_id}
    removed = bool(REMOVED_BINDING_FIELDS & set(saved_bindings) or REMOVED_GIMMICK_SECTION in saved_links)
    unknown_bindings = set(saved_bindings) - set(specs) - REMOVED_BINDING_FIELDS
    unknown_sections = set(saved_links) - link_sections - {REMOVED_GIMMICK_SECTION}
    if unknown_bindings or unknown_sections:
        unknown = sorted(unknown_bindings | unknown_sections)
        raise ValueError(f"Unrecognized layout entries: {', '.join(unknown)}.")
    bindings: dict[str, str | list[str]] = {}
    reset_fixed_keys = 0
    for field, spec in specs.items():
        if field not in saved_bindings:
            bindings[field] = (
                DEFAULTS[field].split()
                if spec.validation == ValidationType.KEY_COMBO else DEFAULTS[field]
            )
            continue
        value = saved_bindings[field]
        if spec.validation == ValidationType.KEY_COMBO:
            if not isinstance(value, list) or len(value) != 2 or not all(
                isinstance(token, str) for token in value
            ):
                raise ValueError(f"'{spec.ui_label}' must contain two text fields.")
        elif not isinstance(value, str):
            raise ValueError(f"'{spec.ui_label}' must be text.")
        if spec.fixed_key and (
            (isinstance(value, list) and value[1] != spec.fixed_key)
            or (isinstance(value, str) and value != spec.fixed_key)
        ):
            value = (
                DEFAULTS[field].split()
                if spec.validation == ValidationType.KEY_COMBO else DEFAULTS[field]
            )
            reset_fixed_keys += 1
        bindings[field] = value
    links: dict[str, bool] = {}
    for section in link_sections:
        value = saved_links.get(section, True)
        if not isinstance(value, bool):
            raise ValueError(f"The link setting for '{section}' must be true or false.")
        links[section] = value
    for spec in BINDINGS:
        if (
            spec.linked_setting_id and links[spec.ui_section]
            and spec.setting_id in saved_bindings and spec.linked_setting_id in saved_bindings
            and bindings[spec.setting_id] != bindings[spec.linked_setting_id]
        ):
            raise ValueError(f"'{spec.ui_label}' does not match its linked menu key.")
    missing = len(set(specs) - set(saved_bindings)) + len(link_sections - set(saved_links))
    return bindings, links, missing, removed, reset_fixed_keys
