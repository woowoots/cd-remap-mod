import json
import os
import sys
from collections import defaultdict
from typing import Any

from PySide6.QtCore import QIODevice, QSaveFile, QSettings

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
    UI_SECTION_MOVEMENT_KEYS,
    UI_SECTION_PHOTO_MODE,
    UI_SECTION_PINBALL,
    UI_SECTION_REMOTE_CONTROL,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_TRADE,
)
from rebind_core.parser import get_customizable_key_rows, get_customizable_keys, normalize_user_key
from rebind_core.types import ValidationType
from rebind_core.validation import validate_values

from .output_files import write_output_pair

from .ui_state import AvailableKeyState, BindingField, BindingSection, InitialUIState


OUTPUT_DIR_SEGMENTS = ("Movement_keys_rebind", "files", "0012", "ui")


LAYOUT_VERSION = 2


FALLBACK_AVAILABLE_KEYS = ["a", "d", "s", "w"]


FALLBACK_AVAILABLE_ROWS = ["a d s w"]

REMOVED_GIMMICK_FIELDS = frozenset({
    "gimmick_a", "gimmick_b", "gimmick_x", "gimmick_y",
    "gimmick_left", "gimmick_right", "gimmick_aim", "gimmick_camera",
})
REMOVED_BINDING_FIELDS = REMOVED_GIMMICK_FIELDS | {
    "housing_fill_path", "interaction_rt", "fishing_end", "milking_end",
}
REMOVED_GIMMICK_SECTION = "Gimmicks / interactive mechanics"

UI_SECTION_MINIGAMES = "Minigames"
MINIGAME_UI_SUBGROUPS = {
    "General": (
        "minigame_start", "minigame_instructions", "minigame_leaderboard", "minigame_cancel",
    ),
    "Cards": (
        "card_view_hand", "card_check", "card_all_in", "card_half_raise",
        "card_raise", "card_call", "card_fold",
    ),
    "Pinball / Claw machine - shared": ("pinball_launch",),
    "Pinball": ("pinball_left", "pinball_left_key2", "pinball_right", "pinball_right_key2"),
    "Claw machine": ("claw_shake", "claw_a", "claw_x", "claw_y"),
    "Arm wrestling": ("arm_wrestling_strength", "arm_wrestling_qte"),
    "Rock paper scissors": ("rock_paper_start_rock", "rock_paper_paper", "rock_paper_scissors"),
    "Fishing": ("fishing_reel",),
    "Milking cow": ("milking_left", "milking_right"),
}
UI_BINDING_REFERENCES = {
    UI_SECTION_ROCK_PAPER_SCISSORS: (
        ("rock_paper_start_rock", "Start / Rock (Menu 2)", "slot2"),
        ("rock_paper_paper", "Paper (Menu 4)", "slot4"),
        ("rock_paper_scissors", "Scissors (Menu 7)", "ui_details"),
    ),
    UI_SECTION_CARD_MINIGAMES: (
        ("card_call", "Call (shared Start / Bet)", "minigame_start"),
    ),
}


UI_SECTION_DESCRIPTIONS = {
    UI_SECTION_MOVEMENT_KEYS: "Keep these four keys unique and separate from other groups, except editable minigame actions.",
    UI_SECTION_MENU_NAVIGATION: "Left and right must be different. These may overlap menu actions.",
    UI_SECTION_MENU_NAVIGATION_2: "Keep these unique and separate from the other key groups.",
    UI_SECTION_MENU_ACTION_KEYS: "Menus 1-7 must be unique. Menu 7 remaps other U-bound UI actions.",
    UI_SECTION_AXIOM_FORCE: "Set the hold duration in seconds. Use 0 to disable the hold.",
    UI_SECTION_ENTER_GAME: "Keyboard key used to continue from title and start-game prompts.",
    UI_SECTION_CURSOR: "Key 1 is a simultaneous combo; Key 2 is an alternative single key. Leave either alternative blank to use only the other. Generic 'shift' is supported for the combo.",
    UI_SECTION_HOUSING: "Housing actions and controls.",
    UI_SECTION_TRADE: "Transfer items and choose the transfer modifier. Generic 'shift' is supported.",
    UI_SECTION_BARBER: "Barber and DyeView keyboard controls. Mouse and wheel controls remain unchanged.",
    UI_SECTION_PHOTO_MODE: "Camera movement follows Movement keys. Camera rotation, selection, and mouse close remain unchanged.",
    UI_SECTION_CARD_MINIGAMES: "Call follows General Start / Bet.",
    UI_SECTION_ROCK_PAPER_SCISSORS: "Read-only shared controls. Change Menu 2, Menu 4 or Menu 7 in Menu action keys.",
    UI_SECTION_MINIGAMES: "Editable minigame controls can use movement keys. Pinball / Claw Launch must differ from their other controls.",
}


UI_MINIGAME_SECTIONS = (
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_PINBALL,
    UI_SECTION_CLAW_MACHINE,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_FISHING,
    UI_SECTION_MILKING_COW,
)

UI_CONTEXT_SECTIONS = (
    UI_SECTION_REMOTE_CONTROL, UI_SECTION_MINIGAMES, UI_SECTION_BARBER,
    UI_SECTION_HOUSING, UI_SECTION_TRADE, UI_SECTION_PHOTO_MODE,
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
    def __init__(self, base_dir: str | None = None, *, settings_dir: str | None = None) -> None:
        self.base_dir = base_dir or _base_dir()
        self.settings_dir = (
            settings_dir if settings_dir is not None else os.path.join(self.base_dir, "settings")
        )
        if not self.settings_dir:
            raise OSError("The application settings directory could not be located.")
        self.session_path = os.path.join(self.settings_dir, "last-session.json")

    def load_session_preferences(self) -> tuple[bool, str]:
        settings = QSettings(
            os.path.join(self.settings_dir, "settings.ini"), QSettings.Format.IniFormat
        )
        enabled = settings.value("remember_layout", False)
        path = settings.value("last_layout_path", "")
        if settings.status() != QSettings.Status.NoError:
            raise OSError(f"Could not read application settings: {settings.status().name}.")
        if isinstance(enabled, str) and enabled.lower() in ("true", "false"):
            enabled = enabled.lower() == "true"
        if type(enabled) is not bool or not isinstance(path, str):
            raise ValueError("The application settings contain invalid session preferences.")
        return enabled, path

    def save_session_preferences(self, enabled: bool, path: str) -> None:
        os.makedirs(self.settings_dir, exist_ok=True)
        settings = QSettings(
            os.path.join(self.settings_dir, "settings.ini"), QSettings.Format.IniFormat
        )
        settings.setValue("remember_layout", enabled)
        settings.setValue("last_layout_path", path)
        settings.sync()
        if settings.status() != QSettings.Status.NoError:
            raise OSError(f"Could not save application settings: {settings.status().name}.")

    def _available_key_state(self, source: str) -> AvailableKeyState:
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

    def get_initial_state(self) -> InitialUIState:
        vanilla_dir = os.path.join(self.base_dir, "vanilla_sources_files")
        inputmap_path = os.path.join(vanilla_dir, "inputmap.xml")
        inputmap_common_path = os.path.join(vanilla_dir, "inputmap_common.xml")
        if not os.path.isfile(inputmap_path):
            inputmap_path = ""
        if not os.path.isfile(inputmap_common_path):
            inputmap_common_path = ""

        grouped_specs: dict[str, list[BindingField]] = defaultdict(list)
        housing_groups = {
            field: title for title, fields in HOUSING_UI_SUBGROUPS.items() for field in fields
        }
        housing_order = {field: index for index, field in enumerate(housing_groups)}
        minigame_groups = {
            field: title for title, fields in MINIGAME_UI_SUBGROUPS.items() for field in fields
        }
        minigame_order = {field: index for index, field in enumerate(minigame_groups)}
        for spec in BINDINGS:
            display_section = (
                UI_SECTION_MINIGAMES
                if spec.ui_section in UI_MINIGAME_SECTIONS
                else spec.ui_section
            )
            group = (
                housing_groups[spec.field] if spec.ui_section == UI_SECTION_HOUSING
                else minigame_groups[spec.field] if spec.ui_section in UI_MINIGAME_SECTIONS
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
                    "linked_to": "",
                    "link_section": "",
                    "group": minigame_groups[field],
                    "group_description": UI_SECTION_DESCRIPTIONS.get(title, ""),
                    "reference_to": source,
                    "alternative_group": "",
                }
                grouped_specs[UI_SECTION_MINIGAMES].append(reference)

        grouped_specs[UI_SECTION_HOUSING].sort(
            key=lambda field: housing_order[field["field"]]
        )
        grouped_specs[UI_SECTION_MINIGAMES].sort(
            key=lambda field: minigame_order[field["field"]]
        )
        section_order = [title for title in UI_SECTION_ORDER if title in grouped_specs]
        section_order.extend(
            title for title in grouped_specs if title not in UI_SECTION_ORDER
        )
        sections: list[BindingSection] = [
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

    def load_available_keys(self, source: str) -> AvailableKeyState:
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
        output_inputmap = os.path.join(output_dir, "inputmap.xml")
        output_inputmap_common = os.path.join(output_dir, "inputmap_common.xml")
        write_output_pair(output_dir, (
            ("inputmap.xml", inputmap_text),
            ("inputmap_common.xml", inputmap_common_text),
        ))

        return {"ok": True, "files": [output_inputmap, output_inputmap_common]}
