"""Automatic session restoration and snapshot lifecycle."""

import os
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QObject, QSignalBlocker, QTimer
from PySide6.QtWidgets import QCheckBox, QLineEdit

from .service import RebindService


@dataclass
class SessionCallbacks:
    finish_edit: Callable[[], None]
    is_editing: Callable[[], bool]
    is_applying_layout: Callable[[], bool]
    bindings: Callable[[], dict[str, str | list[str]]]
    apply_layout: Callable[[dict[str, str | list[str]], dict[str, bool]], None]
    feedback: Callable[[str, str, str], None]
    loaded_feedback: Callable[[str, int, bool, int, str], None]
    feedback_text: Callable[[], str]


class SessionController:
    def __init__(
        self, parent: QObject, service: RebindService, remember: QCheckBox,
        entries: dict[str, QLineEdit], combo_entries: dict[str, QLineEdit],
        link_checks: dict[str, QCheckBox], callbacks: SessionCallbacks,
    ) -> None:
        self.service = service
        self.remember = remember
        self.entries = entries
        self.combo_entries = combo_entries
        self.link_checks = link_checks
        self.callbacks = callbacks
        self.layout_path = ""
        self.dirty = False
        self.suspended = False
        self.save_error = ""
        self.timer = QTimer(parent)
        self.timer.setSingleShot(True)
        self.timer.setInterval(400)
        self.timer.timeout.connect(self.save_snapshot)

    def initialize(self) -> None:
        if not self.entries:
            self.remember.setEnabled(False)
            return
        try:
            enabled, self.layout_path = self.service.load_session_preferences()
        except (OSError, UnicodeError, ValueError) as exc:
            self.remember.setEnabled(False)
            self.suspended = True
            self.callbacks.feedback(f"Could not read session settings: {exc}", "error", "")
            return
        self.remember.setChecked(enabled)
        self.remember.toggled.connect(self.toggle_remember)
        for entry in (*self.entries.values(), *self.combo_entries.values()):
            entry.textChanged.connect(self.changed)
        for check in self.link_checks.values():
            check.toggled.connect(self.changed)
        if not enabled:
            return
        try:
            bindings, links, missing, removed, reset_fixed_keys = self.service.load_layout(self.service.session_path)
        except FileNotFoundError:
            return
        except (OSError, UnicodeError, ValueError) as exc:
            self.suspended = True
            self.callbacks.feedback(
                f"Could not restore the previous session: {exc} "
                "Automatic saving is paused. Load a layout or reset defaults to resume.",
                "error", self.service.session_path,
            )
            return
        self.callbacks.apply_layout(bindings, links)
        self.callbacks.loaded_feedback(
            "Previous session restored", missing, removed, reset_fixed_keys, self.service.session_path
        )

    def persist_preferences(self, context: str = "") -> bool:
        if not self.remember.isEnabled():
            self.callbacks.feedback(
                f"{context}Session settings are unavailable; they were not overwritten.", "error", ""
            )
            return False
        try:
            self.service.save_session_preferences(self.remember.isChecked(), self.layout_path)
        except (OSError, UnicodeError) as exc:
            self.callbacks.feedback(f"{context}Could not save session settings: {exc}", "error", "")
            return False
        return True

    def toggle_remember(self, enabled: bool) -> None:
        self.callbacks.finish_edit()
        if not self.persist_preferences():
            with QSignalBlocker(self.remember):
                self.remember.setChecked(not enabled)
            return
        self.timer.stop()
        if enabled:
            self.changed()

    def changed(self, *_args: str | bool) -> None:
        if self.callbacks.is_applying_layout():
            return
        self.dirty = True
        self.queue_save()

    def queue_save(self) -> None:
        if (
            self.dirty and self.remember.isChecked()
            and not self.suspended and not self.callbacks.is_editing()
        ):
            self.timer.start()

    def resume(self) -> None:
        self.suspended = False
        self.changed()

    def discard_changes(self) -> None:
        self.dirty = False

    def save_snapshot(self) -> bool:
        if (
            not self.dirty or not self.remember.isChecked()
            or self.suspended or self.callbacks.is_editing()
        ):
            return True
        try:
            os.makedirs(self.service.settings_dir, exist_ok=True)
            self.service.save_layout(
                self.service.session_path, self.callbacks.bindings(),
                {section: check.isChecked() for section, check in self.link_checks.items()},
            )
        except (OSError, UnicodeError) as exc:
            self.save_error = f"Could not automatically save the session: {exc}"
            self.callbacks.feedback(self.save_error, "error", "")
            return False
        self.dirty = False
        if self.save_error and self.callbacks.feedback_text() == self.save_error:
            self.callbacks.feedback("Session saved automatically.", "success", self.service.session_path)
        self.save_error = ""
        return True
