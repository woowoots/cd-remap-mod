import os
import sys
from typing import Any

from PySide6.QtCore import QSettings

from rebind_core.engine import generate_rebind_outputs
from rebind_core.rule_catalog import BINDINGS, DEFAULTS
from rebind_core.parser import (
    MissingCustomizeSectionError, get_customizable_key_rows, get_customizable_keys, normalize_user_key,
)
from rebind_core.types import ValidationType
# Retained for callers that imported UI metadata from this module.
from rebind_core.ui_sections import MINIGAME_UI_SUBGROUPS, UI_CONTEXT_SECTIONS, UI_SECTION_MINIGAMES
from rebind_core.validation import validate_values

from .layouts import load_layout, save_layout
from .output_files import write_output_pair
from .ui_state import AvailableKeyState, InitialUIState, build_sections


OUTPUT_DIR_SEGMENTS = ("Movement_keys_rebind", "files", "0012", "ui")


FALLBACK_AVAILABLE_KEYS = ["a", "d", "s", "shift", "w"]


FALLBACK_AVAILABLE_ROWS = ["a d s shift w"]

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
            "notice": "Select inputmap.xml to load all usable keys. Only W, A, S, D, and Shift are available for now.",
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

        return {
            "sections": build_sections(),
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
        save_layout(path, bindings, links)

    def load_layout(
        self, path: str
    ) -> tuple[dict[str, str | list[str]], dict[str, bool], int, bool, int]:
        return load_layout(path)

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
            value = values.get(spec.setting_id, "")
            if not isinstance(value, str):
                return {"ok": False, "error": f"'{spec.ui_label}' must be text."}
            normalized_values[spec.setting_id] = (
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

        key_values = {spec.setting_id: normalized_values[spec.setting_id] for spec in BINDINGS}
        try:
            inputmap_text, inputmap_common_text = generate_rebind_outputs(
                inputmap_path,
                inputmap_common_path,
                key_values,
            )
        except MissingCustomizeSectionError as exc:
            return {"ok": False, "error": str(exc)}

        output_dir = os.path.join(self.base_dir, *OUTPUT_DIR_SEGMENTS)
        output_inputmap = os.path.join(output_dir, "inputmap.xml")
        output_inputmap_common = os.path.join(output_dir, "inputmap_common.xml")
        write_output_pair(output_dir, (
            ("inputmap.xml", inputmap_text),
            ("inputmap_common.xml", inputmap_common_text),
        ))

        return {"ok": True, "files": [output_inputmap, output_inputmap_common]}
