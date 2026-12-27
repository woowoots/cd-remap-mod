import os
import sys
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QCloseEvent, QFocusEvent, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication, QBoxLayout, QButtonGroup, QCheckBox, QFrame, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from rebind_core.rule_catalog import BINDINGS
from rebind_core.ui_sections import UI_CONTEXT_SECTIONS

from .key_preview import render_available_keys
from .reset import category_default_values, default_layout_values
from .sections import SectionBuilderContext, append_section
from .service import RebindService, _base_dir
from .session import SessionCallbacks, SessionController
from .styles import STYLESHEET
from .widgets import GeneratedDialog


class RebindWindow(QMainWindow):
    def __init__(self, service: RebindService) -> None:
        super().__init__()
        self.service = service
        self.entries: dict[str, QLineEdit] = {}
        self.reference_entries: dict[str, QLineEdit] = {}
        self.combo_entries: dict[str, QLineEdit] = {}
        self.link_checks: dict[str, QCheckBox] = {}
        self.context_toggles: list[QToolButton] = []
        self.navigation_items: list[tuple[QToolButton, QWidget]] = []
        self._active_entry: QLineEdit | None = None
        self._original_value = ""
        self._applying_layout = False
        self.setWindowTitle("Crimson Desert Key Rebind")
        self.setMinimumSize(510, 480)
        self.resize(810, 900)
        self.setStyleSheet(STYLESHEET)
        self._build_ui()
        self._session = SessionController(
            self, self.service, self.remember_layout_check,
            self.entries, self.combo_entries, self.link_checks,
            SessionCallbacks(
                finish_edit=self._finish_edit,
                is_editing=lambda: self._active_entry is not None,
                is_applying_layout=lambda: self._applying_layout,
                bindings=self._layout_bindings,
                apply_layout=self._apply_layout,
                feedback=self._layout_feedback,
                loaded_feedback=self._loaded_layout_feedback,
                feedback_text=self.layout_status.text,
            ),
        )
        self._session_timer = self._session.timer
        self._load_initial_state()
        self._session.initialize()
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if isinstance(watched, QWidget):
            if any(watched is button for button, _target in self.navigation_items):
                if event.type() == QEvent.Type.Enter:
                    self.navigation_label.setText(watched.toolTip())
                    self.navigation_label.adjustSize()
                    position = watched.mapTo(self, QPoint(0, watched.height() // 2))
                    self.navigation_label.move(
                        position.x() - self.navigation_label.width() - 8,
                        position.y() - self.navigation_label.height() // 2,
                    )
                    self.navigation_label.show()
                    self.navigation_label.raise_()
                elif event.type() in (QEvent.Type.Leave, QEvent.Type.MouseButtonPress):
                    self.navigation_label.hide()
                elif event.type() == QEvent.Type.ToolTip:
                    return True
            if isinstance(event, QMouseEvent) and event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.LeftButton:
                    row: QWidget | None = watched
                    while row is not None and row.objectName() != "binding-row":
                        row = row.parentWidget()
                    entry = None
                    if row is not None and self.isAncestorOf(row):
                        entry = (
                            watched if isinstance(watched, QLineEdit)
                            else row.findChild(QLineEdit, "key-input")
                        )
                    if entry is not None and entry not in (
                        *self.entries.values(), *self.combo_entries.values()
                    ):
                        entry = None
                    if entry is None:
                        self._finish_edit()
                    else:
                        starting = entry is not self._active_entry
                        self._begin_edit(entry)
                        if starting or watched is not entry:
                            return True
            elif (
                event.type() == QEvent.Type.FocusIn
                and isinstance(event, QFocusEvent)
                and event.reason() != Qt.FocusReason.MouseFocusReason
                and isinstance(watched, QLineEdit)
                and watched in (*self.entries.values(), *self.combo_entries.values())
            ):
                self._begin_edit(watched)
            elif event.type() == QEvent.Type.FocusOut and watched is self._active_entry:
                self._finish_edit()
            elif isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress:
                if watched is self._active_entry:
                    if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape):
                        self._finish_edit(cancel=event.key() == Qt.Key.Key_Escape)
                        return True
        return super().eventFilter(watched, event)

    def _begin_edit(self, entry: QLineEdit) -> None:
        if not entry.isEnabled():
            return
        if entry is not self._active_entry:
            self._finish_edit()
            self._active_entry = entry
            self._original_value = entry.text()
            entry.setReadOnly(False)
            entry.setCursor(Qt.CursorShape.IBeamCursor)
            self._set_row_active(entry, True)
            entry.setFocus()
            entry.selectAll()
        else:
            entry.setFocus()

    def _finish_edit(self, cancel: bool = False) -> None:
        entry = self._active_entry
        if entry is None:
            return
        self._active_entry = None
        if cancel:
            entry.setText(self._original_value)
        entry.setReadOnly(True)
        entry.setCursor(
            Qt.CursorShape.PointingHandCursor if entry.isEnabled() else Qt.CursorShape.ArrowCursor
        )
        entry.deselect()
        self._set_row_active(entry, False)
        entry.clearFocus()
        self._session.queue_save()

    @staticmethod
    def _set_row_active(entry: QLineEdit, active: bool) -> None:
        row = entry.parentWidget()
        row.setProperty("active", active)
        row.style().unpolish(row)
        row.style().polish(row)
        row.update()

    def _build_ui(self) -> None:
        central = QWidget()
        central_layout = QHBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        self.setCentralWidget(central)

        self.navigation = QScrollArea()
        self.navigation.setObjectName("section-navigation")
        self.navigation.setFrameShape(QFrame.Shape.NoFrame)
        self.navigation.setWidgetResizable(True)
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.navigation.setFixedWidth(50)
        navigation_content = QWidget()
        navigation_content.setObjectName("section-navigation-content")
        self.navigation_layout = QVBoxLayout(navigation_content)
        self.navigation_layout.setContentsMargins(4, 16, 4, 16)
        self.navigation_layout.setSpacing(0)
        self.navigation_layout.addStretch(1)
        self.navigation.setWidget(navigation_content)
        self.navigation_group = QButtonGroup(self)
        self.navigation_label = QLabel(self)
        self.navigation_label.setObjectName("section-navigation-label")
        self.navigation_label.setTextFormat(Qt.TextFormat.PlainText)
        self.navigation_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.navigation_label.hide()
        self.navigation.verticalScrollBar().valueChanged.connect(
            lambda _value: self.navigation_label.hide()
        )

        scroll = QScrollArea()
        scroll.setObjectName("app-scroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        central_layout.addWidget(scroll, 1)
        central_layout.addWidget(self.navigation)
        self.scroll = scroll
        scroll.verticalScrollBar().valueChanged.connect(self._sync_navigation)
        scroll.verticalScrollBar().rangeChanged.connect(self._sync_navigation)

        content = QWidget()
        content.setObjectName("page")
        content.setMaximumWidth(740)
        self.page = content
        layout = QVBoxLayout(content)
        layout.setContentsMargins(22, 16, 22, 22)
        layout.setSpacing(8)
        scroll.setWidget(content)

        topbar = QHBoxLayout()
        brand = QLabel("CD")
        brand.setObjectName("brand-mark")
        title = QLabel("Crimson Desert\nKEY REBIND")
        title.setObjectName("brand-title")
        topbar.addWidget(brand)
        topbar.addWidget(title)
        topbar.addStretch(1)
        self.load_layout_button = QPushButton("Load layout")
        self.load_layout_button.setObjectName("outline-button")
        self.load_layout_button.setEnabled(False)
        self.load_layout_button.clicked.connect(self._load_layout)
        topbar.addWidget(self.load_layout_button)
        self.save_layout_button = QPushButton("Save layout")
        self.save_layout_button.setObjectName("outline-button")
        self.save_layout_button.setEnabled(False)
        self.save_layout_button.clicked.connect(self._save_layout)
        topbar.addWidget(self.save_layout_button)
        layout.addLayout(topbar)
        self.remember_layout_check = QCheckBox("Remember my layout between sessions")
        self.remember_layout_check.setToolTip(
            "Automatically restore and save a separate session snapshot, not your named layouts."
            f"\nStored in: {self.service.settings_dir}"
        )
        layout.addWidget(self.remember_layout_check, alignment=Qt.AlignmentFlag.AlignRight)
        self.layout_status = QLabel()
        self.layout_status.setObjectName("layout-status")
        self.layout_status.setTextFormat(Qt.TextFormat.PlainText)
        self.layout_status.setWordWrap(True)
        self.layout_status.setVisible(False)
        layout.addWidget(self.layout_status)

        self.inputmap_path = self._path_control("inputmap.xml", "inputmap")
        self.inputmap_common_path = self._path_control("inputmap_common.xml", "inputmap_common")
        paths_card, paths_layout = self._card("SOURCE FILES", "Vanilla input files")
        path_rows = QFormLayout()
        path_rows.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        path_rows.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        path_rows.setHorizontalSpacing(12)
        path_rows.setVerticalSpacing(8)
        for control in (self.inputmap_path, self.inputmap_common_path):
            path_rows.addRow(control["label"], control["row"])
        paths_layout.addLayout(path_rows)
        layout.addWidget(paths_card)

        keys_header = QHBoxLayout()
        self.keys_toggle = QToolButton()
        self.keys_toggle.setObjectName("keys-toggle")
        self.keys_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        self.keys_toggle.setText("Usable keys")
        self.keys_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.keys_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.keys_toggle.setCheckable(True)
        self.keys_toggle.toggled.connect(self._toggle_available_keys)
        keys_header.addWidget(self.keys_toggle)
        keys_header.addStretch(1)
        self.key_count = QLabel()
        self.key_count.setObjectName("key-count")
        keys_header.addWidget(self.key_count)
        layout.addLayout(keys_header)
        self.keys_details = QWidget()
        keys_layout = QVBoxLayout(self.keys_details)
        keys_layout.setContentsMargins(0, 0, 0, 0)
        keys_layout.setSpacing(6)
        self.keyboard_preview = QFrame()
        self.keyboard_preview.setObjectName("keyboard-preview")
        self.keyboard_layout = QVBoxLayout(self.keyboard_preview)
        self.keyboard_layout.setContentsMargins(10, 10, 10, 10)
        self.keyboard_layout.setSpacing(8)
        keys_layout.addWidget(self.keyboard_preview)
        self.keys_notice = QLabel()
        self.keys_notice.setObjectName("helper-copy")
        self.keys_notice.setWordWrap(True)
        keys_layout.addWidget(self.keys_notice)
        self.keys_details.setVisible(False)
        layout.addWidget(self.keys_details)

        binding_header = QHBoxLayout()
        binding_title = QLabel("Key bindings")
        binding_title.setObjectName("section-heading")
        binding_header.addWidget(binding_title)
        binding_header.addStretch(1)
        self.reset_button = QPushButton("Reset defaults")
        self.reset_button.setObjectName("quiet-button")
        self.reset_button.clicked.connect(self._reset_defaults)
        binding_header.addWidget(self.reset_button)
        layout.addLayout(binding_header)

        self.binding_list = QFrame()
        self.binding_list.setObjectName("binding-list")
        self.bindings_layout = QVBoxLayout(self.binding_list)
        self.bindings_layout.setContentsMargins(0, 0, 0, 0)
        self.bindings_layout.setSpacing(0)
        layout.addWidget(self.binding_list)

        footer = QHBoxLayout()
        self.status_label = QLabel("Loading your setup…")
        self.status_label.setObjectName("status")
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        footer.addStretch(1)
        self.generate_button = QPushButton("Generate mod files  →")
        self.generate_button.setObjectName("primary-button")
        self.generate_button.clicked.connect(self._generate)
        footer.addWidget(self.generate_button)
        layout.addLayout(footer)
        layout.addStretch(1)

    def _path_control(self, title: str, key: str) -> dict[str, Any]:
        label = QLabel(title)
        label.setObjectName("field-label")
        path_input = QLineEdit()
        path_input.setObjectName("path-input")
        path_input.setMinimumWidth(60)
        path_input.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        path_input.setClearButtonEnabled(True)
        path_input.setPlaceholderText(f"Choose {title}")
        browse = QPushButton("Browse")
        browse.setObjectName("outline-button")
        browse.clicked.connect(lambda: self._browse(key))
        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(path_input, 1)
        row.addWidget(browse)
        if key == "inputmap":
            path_input.editingFinished.connect(self._refresh_available_keys)
        return {"label": label, "input": path_input, "row": row}

    def _card(self, eyebrow: str, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 9, 12, 10)
        layout.setSpacing(5)
        header = QHBoxLayout()
        copy = QVBoxLayout()
        copy.setSpacing(3)
        copy.addWidget(self._eyebrow(eyebrow))
        if title:
            label = QLabel(title)
            label.setObjectName("card-heading")
            copy.addWidget(label)
        header.addLayout(copy, 1)
        layout.addLayout(header)
        return card, layout

    @staticmethod
    def _eyebrow(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("eyebrow")
        return label

    def _load_initial_state(self) -> None:
        try:
            state = self.service.get_initial_state()
        except OSError as exc:
            self._set_status(f"Could not load source files: {exc}", "error")
            return

        self.inputmap_path["input"].setText(state["inputmap_path"])
        self.inputmap_common_path["input"].setText(state["inputmap_common_path"])

        section_context = SectionBuilderContext(
            layout=self.bindings_layout,
            entries=self.entries,
            reference_entries=self.reference_entries,
            combo_entries=self.combo_entries,
            context_toggles=self.context_toggles,
            add_navigation_item=self._add_navigation_item,
            add_link_check=self._add_link_check,
            section_toggled=self._section_toggled,
            reset_category=self._reset_category,
        )
        for section in state["sections"]:
            if section["title"] == UI_CONTEXT_SECTIONS[0]:
                group_header = QWidget()
                group_header.setObjectName("category-group-header")
                self.context_header = group_header
                header_layout = QHBoxLayout(group_header)
                header_layout.setContentsMargins(0, 0, 12, 0)
                header_layout.setSpacing(8)
                heading = QLabel("CATEGORIES")
                heading.setObjectName("category-group-heading")
                header_layout.addWidget(heading)
                header_layout.addStretch(1)
                self.expand_categories_button = QToolButton()
                self.collapse_categories_button = QToolButton()
                for button, text, expanded in (
                    (self.expand_categories_button, "Expand all", True),
                    (self.collapse_categories_button, "Collapse all", False),
                ):
                    button.setObjectName("category-group-action")
                    button.setText(text)
                    button.setAccessibleName(f"{text} categories")
                    button.setCursor(Qt.CursorShape.PointingHandCursor)
                    button.clicked.connect(
                        lambda _checked, expand=expanded: self._set_categories_expanded(expand)
                    )
                    header_layout.addWidget(button)
                self.bindings_layout.addWidget(group_header)
            append_section(section_context, section)
        self.bindings_layout.addStretch(1)
        self.navigation_layout.addStretch(1)
        self._sync_navigation()

        for spec in BINDINGS:
            if spec.linked_setting_id:
                self.entries[spec.linked_setting_id].textChanged.connect(
                    lambda _value, section=spec.ui_section: self._sync_section_links(section)
                )
        for section in state["sections"]:
            for field in section["fields"]:
                if field["reference_to"]:
                    source = self.entries[field["reference_to"]]
                    reference = self.reference_entries[field["field"]]
                    source.textChanged.connect(reference.setText)
                    reference.setText(source.text())
        for section in self.link_checks:
            self._sync_section_links(section)

        self.load_layout_button.setEnabled(True)
        self.save_layout_button.setEnabled(True)
        render_available_keys(self.keyboard_layout, self.key_count, self.keys_notice, state["available"])
        self._set_status(
            "Ready to configure." if not state["available"]["fallback"] else "Choose your vanilla source files to continue."
        )

    def _add_navigation_item(self, title: str, target: QWidget) -> None:
        if title in (
            "Menu navigation 2", "Menu action keys", "Axiom Force", "Enter game", "Cursor",
        ):
            return
        if title == "Menu navigation":
            title = "Menu"
        if self.navigation_items:
            line = QFrame()
            if title == UI_CONTEXT_SECTIONS[0]:
                line.setObjectName("section-navigation-divider")
                line.setFixedSize(20, 1)
                self.navigation_layout.addSpacing(9)
            else:
                line.setObjectName("section-navigation-line")
                line.setFixedSize(1, 9)
            self.navigation_layout.addWidget(line, alignment=Qt.AlignmentFlag.AlignHCenter)
            if title == UI_CONTEXT_SECTIONS[0]:
                self.navigation_layout.addSpacing(9)
        button = QToolButton()
        button.setObjectName("section-navigation-dot")
        button.setText("●")
        button.setToolTip(title)
        button.setAccessibleName(title)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setCheckable(True)
        button.setFixedSize(26, 26)
        self.navigation_group.addButton(button)
        self.navigation_layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.navigation_items.append((button, target))
        button.clicked.connect(
            lambda _checked, dot=button, heading=target: self._navigate_to_section(dot, heading)
        )

    def _navigate_to_section(self, button: QToolButton, target: QWidget) -> None:
        scroll_target = self.context_header if button.toolTip() == UI_CONTEXT_SECTIONS[0] else target
        self.scroll.verticalScrollBar().setValue(scroll_target.mapTo(self.page, QPoint()).y() - 16)
        self._set_active_navigation(button)

    def _set_active_navigation(self, button: QToolButton) -> None:
        button.setChecked(True)
        self.navigation.ensureWidgetVisible(button, 0, 16)

    def _sync_navigation(self, *_args: int) -> None:
        if not self.navigation_items:
            return
        scrollbar = self.scroll.verticalScrollBar()
        if scrollbar.maximum() > 0 and scrollbar.value() == scrollbar.maximum():
            self._set_active_navigation(self.navigation_items[-1][0])
            return
        active = self.navigation_items[0][0]
        for button, target in self.navigation_items:
            if target.mapTo(self.scroll.viewport(), QPoint()).y() > 16:
                break
            active = button
        self._set_active_navigation(active)

    def _section_toggled(self, _expanded: bool) -> None:
        self.page.adjustSize()
        self._sync_navigation()

    def _set_categories_expanded(self, expanded: bool) -> None:
        self._finish_edit()
        for toggle in self.context_toggles:
            toggle.setChecked(expanded)

    def _add_link_check(self, layout: QBoxLayout, section: str) -> None:
        link_check = QCheckBox("Keep menu keys linked")
        link_check.setChecked(True)
        link_check.setToolTip("Linked keys follow menu bindings and cannot be edited separately.")
        link_check.toggled.connect(lambda _checked: self._sync_section_links(section))
        self.link_checks[section] = link_check
        layout.addWidget(link_check)

    def _sync_section_links(self, section: str) -> None:
        linked = self.link_checks[section].isChecked()
        for spec in BINDINGS:
            if spec.ui_section != section or not spec.linked_setting_id:
                continue
            entry = self.entries[spec.setting_id]
            if linked:
                if entry is self._active_entry:
                    self._finish_edit()
                entry.setText(self.entries[spec.linked_setting_id].text())
            entry.setEnabled(not linked)
            entry.setCursor(
                Qt.CursorShape.ArrowCursor if linked else
                Qt.CursorShape.IBeamCursor if entry is self._active_entry else
                Qt.CursorShape.PointingHandCursor
            )
            row = entry.parentWidget()
            row.setCursor(Qt.CursorShape.ArrowCursor if linked else Qt.CursorShape.PointingHandCursor)
            if row.property("editable") != (not linked):
                row.setProperty("editable", not linked)
                row.style().unpolish(row)
                row.style().polish(row)
                row.update()

    def _toggle_available_keys(self, expanded: bool) -> None:
        self.keys_details.setVisible(expanded)
        self.keys_toggle.setArrowType(
            Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
        )

    def _browse(self, key: str) -> None:
        current = self.inputmap_path["input"] if key == "inputmap" else self.inputmap_common_path["input"]
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose source XML",
            current.text() or _base_dir(),
            "XML files (*.xml);;All files (*)",
        )
        if path:
            current.setText(path)
            if key == "inputmap":
                self._refresh_available_keys()
            else:
                self._set_status("Source path updated.")

    def _refresh_available_keys(self) -> None:
        try:
            state = self.service.load_available_keys(self.inputmap_path["input"].text())
        except (OSError, UnicodeError) as exc:
            self._set_status(f"Could not read inputmap.xml: {exc}", "error")
            return
        render_available_keys(self.keyboard_layout, self.key_count, self.keys_notice, state)
        self._set_status(
            "Choose your vanilla source files to continue." if state["fallback"] else "Allowed keys refreshed."
        )

    def _layout_feedback(self, message: str, kind: str, path: str = "") -> None:
        self.layout_status.setText(message)
        self.layout_status.setToolTip(path)
        self.layout_status.setProperty("kind", kind)
        self.layout_status.style().unpolish(self.layout_status)
        self.layout_status.style().polish(self.layout_status)
        self.layout_status.setVisible(True)

    def _layout_error(self, message: str) -> None:
        self._layout_feedback(message, "error")
        QMessageBox.warning(self, "Layout error", message)

    def _layout_bindings(self) -> dict[str, str | list[str]]:
        return {
            field: [entry.text(), self.combo_entries[field].text()]
            if field in self.combo_entries else entry.text()
            for field, entry in self.entries.items()
        }

    @property
    def _layout_path(self) -> str:
        return self._session.layout_path

    @_layout_path.setter
    def _layout_path(self, path: str) -> None:
        self._session.layout_path = path

    @property
    def _session_suspended(self) -> bool:
        return self._session.suspended

    def _save_session_snapshot(self) -> bool:
        return self._session.save_snapshot()

    def closeEvent(self, event: QCloseEvent) -> None:
        self._finish_edit()
        self._session_timer.stop()
        if not self._save_session_snapshot():
            choice = QMessageBox.question(
                self, "Session save failed",
                f"{self.layout_status.text()}\nClose without saving?",
                QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if choice != QMessageBox.StandardButton.Discard:
                event.ignore()
                return
            self._session.discard_changes()
        super().closeEvent(event)

    def _save_layout(self) -> None:
        self._finish_edit()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save key layout", self._layout_path or os.path.join(self.service.base_dir, "key-layout.json"),
            "JSON files (*.json)",
        )
        if not path:
            return
        if not os.path.splitext(path)[1]:
            path += ".json"
        bindings = self._layout_bindings()
        links = {section: check.isChecked() for section, check in self.link_checks.items()}
        try:
            self.service.save_layout(path, bindings, links)
        except (OSError, UnicodeError) as exc:
            self._layout_error(f"Could not save layout: {exc}")
            return
        self._layout_path = path
        self._layout_feedback(f"Layout saved: {os.path.basename(path)}", "success", path)
        self._session.persist_preferences("Layout saved. ")

    def _load_layout(self) -> None:
        self._finish_edit()
        path, _ = QFileDialog.getOpenFileName(
            self, "Load key layout", self._layout_path or self.service.base_dir, "JSON files (*.json)"
        )
        if not path:
            return
        try:
            bindings, links, missing, removed_settings, reset_fixed_keys = self.service.load_layout(path)
        except (OSError, UnicodeError, ValueError) as exc:
            self._layout_error(f"Could not load layout: {exc}")
            return
        self._apply_layout(bindings, links)
        self._layout_path = path
        self._loaded_layout_feedback(
            f"Layout loaded: {os.path.basename(path)}", missing, removed_settings, reset_fixed_keys, path
        )
        self._session.persist_preferences("Layout loaded. ")
        self._session.resume()

    def _loaded_layout_feedback(
        self, message: str, missing: int, removed: bool, reset_fixed_keys: int, path: str
    ) -> None:
        if missing:
            message += f" ({missing} missing settings initialized from defaults or menu links.)"
        if removed:
            message += " Removed settings were ignored."
        if reset_fixed_keys:
            message += f" {reset_fixed_keys} fixed-key settings were reset to defaults."
        self._layout_feedback(message, "success", path)

    def _apply_layout(self, bindings: dict[str, str | list[str]], links: dict[str, bool]) -> None:
        self._applying_layout = True
        try:
            for check in self.link_checks.values():
                check.setChecked(False)
            for field, value in bindings.items():
                if isinstance(value, list):
                    self.entries[field].setText(value[0])
                    self.combo_entries[field].setText(value[1])
                else:
                    self.entries[field].setText(value)
            for section, linked in links.items():
                self.link_checks[section].setChecked(linked)
        finally:
            self._applying_layout = False

    def _reset_defaults(self) -> None:
        self._finish_edit()
        self._apply_layout(
            default_layout_values(self.combo_entries),
            {section: True for section in self.link_checks},
        )
        was_suspended = self._session_suspended
        self._session.resume()
        if was_suspended and self.remember_layout_check.isChecked():
            self._layout_feedback("Automatic session saving resumed.", "success")
        self._set_status("Default bindings restored.")

    def _reset_category(self, title: str, fields: tuple[str, ...]) -> None:
        choice = QMessageBox.question(
            self, f"Reset {title}",
            f"Reset {title} keys to defaults?\n\n"
            "Linked keys will continue to follow their menu keys.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if choice != QMessageBox.StandardButton.Yes:
            return
        self._finish_edit()
        linked_sections = {section for section, check in self.link_checks.items() if check.isChecked()}
        for field, value in category_default_values(fields, linked_sections).items():
            if field in self.combo_entries:
                first, second = value.split()
                self.entries[field].setText(first)
                self.combo_entries[field].setText(second)
            else:
                self.entries[field].setText(value)
        self._set_status(f"{title} defaults restored.")

    def _generate(self) -> None:
        scroll_position = self.scroll.verticalScrollBar().value()
        self._finish_edit()
        values = self._binding_values()
        self._set_status("Validating bindings and generating files…")
        try:
            result = self.service.generate(
                values,
                self.inputmap_path["input"].text(),
                self.inputmap_common_path["input"].text(),
            )
        except (OSError, UnicodeError) as exc:
            self._set_status(f"Generation failed: {exc}", "error")
            return
        if not result["ok"]:
            self._set_status(result["error"], "error")
            return
        self._set_status(
            "Mod files generated successfully.",
            "success",
        )
        self.scroll.verticalScrollBar().setValue(scroll_position)
        dialog = GeneratedDialog(self, result["files"])
        dialog.exec()
        dialog.deleteLater()
        self.scroll.verticalScrollBar().setValue(scroll_position)

    def _set_status(self, message: str, kind: str = "info") -> None:
        self.status_label.setText(message)
        self.status_label.setProperty("kind", kind)
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def _binding_values(self) -> dict[str, str]:
        return {
            field: (
                f"{entry.text()} {self.combo_entries[field].text()}"
                if field in self.combo_entries else entry.text()
            )
            for field, entry in self.entries.items()
        }


def run_gui() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Crimson Desert Key Rebind")
    app.setStyle("Fusion")
    window = RebindWindow(RebindService())
    window.show()
    app.exec()
