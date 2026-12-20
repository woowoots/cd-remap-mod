import json
import os
import sys
from collections import defaultdict
from typing import Any

from PySide6.QtCore import QIODevice, QSaveFile

from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import (
    BINDINGS,
    DEFAULTS,
    HOUSING_UI_SUBGROUPS,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_AXIOM_FORCE,
    UI_SECTION_BARBER,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_CLAW_MACHINE,
    UI_SECTION_CURSOR,
    UI_SECTION_ENTER_GAME,
    UI_SECTION_FISHING,
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_HOUSING,
    UI_SECTION_MENU_ACTION_KEYS,
    UI_SECTION_MENU_NAVIGATION,
    UI_SECTION_MENU_NAVIGATION_2,
    UI_SECTION_MILKING_COW,
    UI_SECTION_MINIGAME_COMBINATIONS,
    UI_SECTION_MOVEMENT_KEYS,
    UI_SECTION_PINBALL,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_TRADE,
)
from rebind_core.parser import get_customizable_key_rows, get_customizable_keys, normalize_user_key
from rebind_core.types import ValidationType
from rebind_core.validation import validate_values


OUTPUT_DIR_SEGMENTS = ("Movement_keys_rebind", "files", "0012", "ui")


LAYOUT_VERSION = 1


FALLBACK_AVAILABLE_KEYS = ["a", "d", "s", "w"]


FALLBACK_AVAILABLE_ROWS = ["a d s w"]

REMOVED_GIMMICK_FIELDS = frozenset({
    "gimmick_a", "gimmick_b", "gimmick_x", "gimmick_y",
    "gimmick_left", "gimmick_right", "gimmick_aim", "gimmick_camera",
})
REMOVED_BINDING_FIELDS = REMOVED_GIMMICK_FIELDS | {"housing_fill_path", "interaction_rt"}
REMOVED_GIMMICK_SECTION = "Gimmicks / interactive mechanics"

UI_SECTION_CLAW_PINBALL = "Claw machine / Pinball"
CLAW_PINBALL_UI_SUBGROUPS = {
    "Pinball": ("pinball_left", "pinball_right"),
    "Common": ("pinball_launch", "pinball_shake"),
    "Claw machine": ("claw_a", "claw_x", "claw_y"),
}


UI_SECTION_DESCRIPTIONS = {
    UI_SECTION_MOVEMENT_KEYS: "Keep these four keys unique and separate from other groups.",
    UI_SECTION_MENU_NAVIGATION: "Left and right must be different. These may overlap menu actions.",
    UI_SECTION_MENU_NAVIGATION_2: "Keep these unique and separate from the other key groups.",
    UI_SECTION_MENU_ACTION_KEYS: "Each slot must be unique. Actions may overlap menu navigation.",
    UI_SECTION_AXIOM_FORCE: "Set the hold duration in seconds. Use 0 to disable the hold.",
    UI_SECTION_ENTER_GAME: "Keyboard key used to continue from title and start-game prompts.",
    UI_SECTION_CURSOR: "Key 1 is a simultaneous combo; Key 2 is an alternative single key. Generic 'shift' is supported for the combo.",
    UI_SECTION_HOUSING: "Housing actions and controls.",
    UI_SECTION_TRADE: "Transfer items and choose the transfer modifier. Generic 'shift' is supported.",
    UI_SECTION_BARBER: "Barber and DyeView keyboard controls. Mouse and wheel controls remain unchanged.",
    UI_SECTION_GENERAL_MINIGAMES: "Numbered actions may have different effects in each minigame.",
}


UI_MINIGAME_SECTIONS = (
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_CLAW_PINBALL,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_FISHING,
    UI_SECTION_MILKING_COW,
)

UI_CONTEXT_SECTIONS = (
    UI_SECTION_BARBER, UI_SECTION_HOUSING, UI_SECTION_TRADE, *UI_MINIGAME_SECTIONS,
)


UI_SECTION_ORDER = (
    UI_SECTION_MOVEMENT_KEYS,
    UI_SECTION_MENU_NAVIGATION,
    UI_SECTION_MENU_NAVIGATION_2,
    UI_SECTION_MENU_ACTION_KEYS,
    UI_SECTION_ENTER_GAME,
    UI_SECTION_AXIOM_FORCE,
    UI_SECTION_CURSOR,
    *UI_CONTEXT_SECTIONS,
)


def _base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RebindService:
    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = base_dir or _base_dir()

    def _available_key_state(self, source: str) -> dict[str, Any]:
        if source and os.path.isfile(source):
            with open(source, "r", encoding="utf-8") as source_file:
                text = source_file.read()
            keys = get_customizable_keys(text)
            rows = get_customizable_key_rows(text)
            return {
                "keys": keys,
                "rows": rows,
                "notice": f"{len(keys)} usable keys loaded from inputmap.xml.",
                "fallback": False,
            }

        return {
            "keys": FALLBACK_AVAILABLE_KEYS.copy(),
            "rows": FALLBACK_AVAILABLE_ROWS.copy(),
            "notice": "Select inputmap.xml to load all usable keys. Only W, A, S, and D are available for now.",
            "fallback": True,
        }

    def get_initial_state(self) -> dict[str, Any]:
        vanilla_dir = os.path.join(self.base_dir, "vanilla_sources_files")
        inputmap_path = os.path.join(vanilla_dir, "inputmap.xml")
        inputmap_common_path = os.path.join(vanilla_dir, "inputmap_common.xml")
        if not os.path.isfile(inputmap_path):
            inputmap_path = ""
        if not os.path.isfile(inputmap_common_path):
            inputmap_common_path = ""

        grouped_specs: dict[str, list[dict[str, str]]] = defaultdict(list)
        housing_groups = {
            field: title for title, fields in HOUSING_UI_SUBGROUPS.items() for field in fields
        }
        housing_order = {field: index for index, field in enumerate(housing_groups)}
        claw_pinball_groups = {
            field: title for title, fields in CLAW_PINBALL_UI_SUBGROUPS.items() for field in fields
        }
        claw_pinball_order = {field: index for index, field in enumerate(claw_pinball_groups)}
        for spec in BINDINGS:
            display_section = (
                UI_SECTION_GENERAL_MINIGAMES if spec.ui_section == UI_SECTION_MINIGAME_COMBINATIONS
                else UI_SECTION_CLAW_PINBALL
                if spec.ui_section in (UI_SECTION_CLAW_MACHINE, UI_SECTION_PINBALL)
                else spec.ui_section
            )
            group = (
                housing_groups[spec.field] if spec.ui_section == UI_SECTION_HOUSING
                else "Combination actions" if spec.ui_section == UI_SECTION_MINIGAME_COMBINATIONS
                else claw_pinball_groups[spec.field]
                if spec.ui_section in (UI_SECTION_CLAW_MACHINE, UI_SECTION_PINBALL)
                else ""
            )
            grouped_specs[display_section].append(
                {
                    "field": spec.field,
                    "label": spec.ui_label,
                    "default": DEFAULTS[spec.field],
                    "validation": spec.validation.value,
                    "linked_to": spec.linked_to,
                    "link_section": spec.ui_section,
                    "group": group,
                }
            )

        grouped_specs[UI_SECTION_HOUSING].sort(
            key=lambda field: housing_order[field["field"]]
        )
        grouped_specs[UI_SECTION_CLAW_PINBALL].sort(
            key=lambda field: claw_pinball_order[field["field"]]
        )
        section_order = [title for title in UI_SECTION_ORDER if title in grouped_specs]
        section_order.extend(
            title for title in grouped_specs if title not in UI_SECTION_ORDER
        )
        sections = [
            {
                "title": title,
                "description": UI_SECTION_DESCRIPTIONS.get(title, ""),
                "fields": fields,
            }
            for title in section_order
            for fields in (grouped_specs[title],)
        ]
        return {
            "sections": sections,
            "values": DEFAULTS.copy(),
            "inputmap_path": inputmap_path,
            "inputmap_common_path": inputmap_common_path,
            "output_dir": os.path.join(self.base_dir, *OUTPUT_DIR_SEGMENTS),
            "available": self._available_key_state(inputmap_path),
        }

    def load_available_keys(self, source: str) -> dict[str, Any]:
        if not isinstance(source, str):
            raise TypeError("The inputmap path must be text.")
        return self._available_key_state(source.strip())

    def save_layout(
        self, path: str, bindings: dict[str, str | list[str]], links: dict[str, bool]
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
        self, path: str
    ) -> tuple[dict[str, str | list[str]], dict[str, bool], int, bool]:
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
        specs = {spec.field: spec for spec in BINDINGS}
        link_sections = {spec.ui_section for spec in BINDINGS if spec.linked_to}
        removed = bool(REMOVED_BINDING_FIELDS & set(saved_bindings) or REMOVED_GIMMICK_SECTION in saved_links)
        unknown_bindings = set(saved_bindings) - set(specs) - REMOVED_BINDING_FIELDS
        unknown_sections = set(saved_links) - link_sections - {REMOVED_GIMMICK_SECTION}
        if unknown_bindings or unknown_sections:
            unknown = sorted(unknown_bindings | unknown_sections)
            raise ValueError(f"Unrecognized layout entries: {', '.join(unknown)}.")
        bindings: dict[str, str | list[str]] = {}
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
            bindings[field] = value
        links: dict[str, bool] = {}
        for section in link_sections:
            value = saved_links.get(section, True)
            if not isinstance(value, bool):
                raise ValueError(f"The link setting for '{section}' must be true or false.")
            links[section] = value
        for spec in BINDINGS:
            if (
                spec.linked_to and links[spec.ui_section]
                and spec.field in saved_bindings and spec.linked_to in saved_bindings
                and bindings[spec.field] != bindings[spec.linked_to]
            ):
                raise ValueError(f"'{spec.ui_label}' does not match its linked menu key.")
        missing = len(set(specs) - set(saved_bindings)) + len(link_sections - set(saved_links))
        return bindings, links, missing, removed

    def generate(
        self,
        values: dict[str, str],
        inputmap_path: str,
        inputmap_common_path: str,
    ) -> dict[str, Any]:
        if not isinstance(values, dict):
            return {"ok": False, "error": "Key bindings were not received correctly."}

        normalized_values: dict[str, str] = {}
        for spec in BINDINGS:
            value = values.get(spec.field, "")
            if not isinstance(value, str):
                return {"ok": False, "error": f"'{spec.ui_label}' must be text."}
            normalized_values[spec.field] = (
                " ".join(normalize_user_key(token) for token in value.split())
                if spec.validation == ValidationType.KEY_COMBO else normalize_user_key(value)
            )

        for label, path in (
            ("inputmap.xml", inputmap_path),
            ("inputmap_common.xml", inputmap_common_path),
        ):
            if not isinstance(path, str) or not os.path.isfile(path):
                return {"ok": False, "error": f"{label} was not found. Choose the correct source file and try again."}

        with open(inputmap_path, "r", encoding="utf-8") as source_file:
            available_keys = get_customizable_keys(source_file.read())

        is_valid, message = validate_values(normalized_values, available_keys)
        if not is_valid:
            return {"ok": False, "error": message}

        key_values = {spec.field: normalized_values[spec.field] for spec in BINDINGS}
        inputmap_text, inputmap_common_text = generate_rebind_outputs(
            inputmap_path,
            inputmap_common_path,
            key_values,
        )

        output_dir = os.path.join(self.base_dir, *OUTPUT_DIR_SEGMENTS)
        os.makedirs(output_dir, exist_ok=True)
        output_inputmap = os.path.join(output_dir, "inputmap.xml")
        output_inputmap_common = os.path.join(output_dir, "inputmap_common.xml")

        with open(output_inputmap, "w", encoding="utf-8") as output_file:
            output_file.write(inputmap_text)
        with open(output_inputmap_common, "w", encoding="utf-8") as output_file:
            output_file.write(inputmap_common_text)

        return {"ok": True, "files": [output_inputmap, output_inputmap_common]}
