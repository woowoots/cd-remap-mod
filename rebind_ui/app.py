import os
import sys
from typing import Any

from PySide6.QtCore import QEvent, QObject, QPoint, QSignalBlocker, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QFocusEvent, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QFrame, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from rebind_core.rule_catalog import DEFAULTS, BINDINGS
from rebind_core.types import ValidationType

from .service import UI_CONTEXT_SECTIONS, RebindService, _base_dir
from .styles import STYLESHEET
from .widgets import (
    KEYBOARD_ROWS, KEYCAP_LABELS, MOUSE_KEYS, NAVIGATION_ROWS, NUMPAD_ROWS,
    GeneratedDialog, KeycapRow,
)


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
        self._layout_path = ""
        self._active_entry: QLineEdit | None = None
        self._original_value = ""
        self._applying_layout = False
        self._session_dirty = False
        self._session_suspended = False
        self._session_save_error = ""
        self._session_timer = QTimer(self)
        self._session_timer.setSingleShot(True)
        self._session_timer.setInterval(400)
        self._session_timer.timeout.connect(self._save_session_snapshot)
        self.setWindowTitle("Crimson Desert Key Rebind")
        self.setMinimumSize(510, 480)
        self.resize(810, 900)
        self.setStyleSheet(STYLESHEET)
        self._build_ui()
        self._load_initial_state()
        self._initialize_session()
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
        self._queue_session_save()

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
            self._append_section(section)
        self.bindings_layout.addStretch(1)
        self.navigation_layout.addStretch(1)
        self._sync_navigation()

        for spec in BINDINGS:
            if spec.linked_to:
                self.entries[spec.linked_to].textChanged.connect(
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
        self._render_available_keys(state["available"])
        self._set_status(
            "Ready to configure." if not state["available"]["fallback"] else "Choose your vanilla source files to continue."
        )

    def _append_section(self, section: dict[str, Any]) -> None:
        title = section["title"]
        rows_layout = self.bindings_layout
        if title in UI_CONTEXT_SECTIONS:
            category = QToolButton()
            category.setObjectName("category-toggle")
            category.setCursor(Qt.CursorShape.PointingHandCursor)
            category.setText(title)
            category.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            category.setArrowType(Qt.ArrowType.RightArrow)
            category.setCheckable(True)
            category.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.context_toggles.append(category)
            self.bindings_layout.addWidget(category)
            rows = QWidget()
            rows_layout = QVBoxLayout(rows)
            rows_layout.setContentsMargins(0, 0, 0, 0)
            rows_layout.setSpacing(0)
            rows.setVisible(False)
            self.bindings_layout.addWidget(rows)
            category.toggled.connect(rows.setVisible)
            category.toggled.connect(
                lambda expanded, button=category: button.setArrowType(
                    Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
                )
            )
            category.toggled.connect(self._section_toggled)
            self._add_navigation_item(title, category)
            if any(field["linked_to"] and field["link_section"] == title for field in section["fields"]):
                self._add_link_check(rows_layout, title)
            if section["description"]:
                description = QLabel(section["description"])
                description.setObjectName("category-description")
                description.setWordWrap(True)
                rows_layout.addWidget(description)
        else:
            category_label = QLabel(f"◇   {title}")
            category_label.setObjectName("category-heading")
            category_label.setWordWrap(True)
            category_label.setToolTip(section["description"])
            self.bindings_layout.addWidget(category_label)
            self._add_navigation_item(title, category_label)
        previous_group: str | None = None
        for field in section["fields"]:
            if field["group"] != previous_group:
                if field["group"]:
                    group_label = QLabel(field["group"])
                    group_label.setObjectName("binding-subheading")
                    rows_layout.addWidget(group_label)
                previous_group = field["group"]
                alternatives = [
                    item for item in section["fields"]
                    if item["group"] == field["group"] and item["alternative_group"]
                ]
                if alternatives:
                    note = "Key 1 or Key 2 may be left blank; keep at least one set."
                    if any(item["validation"] == ValidationType.KEY_COMBO.value for item in alternatives):
                        note += " To disable Key 1, clear both combo fields."
                    description = QLabel(note)
                    description.setObjectName("category-description")
                    description.setWordWrap(True)
                    rows_layout.addWidget(description)
                if field["group_description"]:
                    description = QLabel(field["group_description"])
                    description.setObjectName("category-description")
                    description.setWordWrap(True)
                    rows_layout.addWidget(description)
                link_section = field["link_section"]
                if link_section != title and any(
                    item["linked_to"] and item["link_section"] == link_section
                    and item["group"] == field["group"]
                    for item in section["fields"]
                ):
                    self._add_link_check(rows_layout, link_section)
            row = QFrame()
            row.setObjectName("binding-row")
            row.setProperty("editable", True)
            row.setCursor(Qt.CursorShape.PointingHandCursor)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(90, 3, 90, 3)
            row_layout.setSpacing(12)
            name = QLabel(field["label"])
            name.setObjectName("binding-name")
            name.setWordWrap(True)
            row_layout.addWidget(name, 3)
            row.setProperty("active", False)
            is_combo = field["validation"] == ValidationType.KEY_COMBO.value
            defaults = field["default"].split() if is_combo else [field["default"]]
            for index, value in enumerate(defaults):
                if index:
                    separator = QLabel("+")
                    separator.setObjectName("combo-separator")
                    row_layout.addWidget(separator)
                entry = QLineEdit(value)
                entry.setObjectName("key-input")
                entry.setCursor(Qt.CursorShape.PointingHandCursor)
                entry.setReadOnly(True)
                entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
                entry.setProperty("field", field["field"])
                entry.setFixedWidth(54 if is_combo else 94)
                entry.setAccessibleName(
                    f"{field['label']} key {index + 1}" if is_combo else field["label"]
                )
                tooltip = field["group_description"] or section["description"]
                if field["alternative_group"]:
                    tooltip += "\nKey 1 and Key 2 are alternatives; at least one must be set."
                    tooltip += (
                        "\nClear both combo fields to disable Key 1."
                        if is_combo else
                        "\nLeave this blank to use only the other alternative."
                    )
                entry.setToolTip(tooltip.strip())
                if not index:
                    name.setBuddy(entry)
                    if field["reference_to"]:
                        self.reference_entries[field["field"]] = entry
                        entry.setEnabled(False)
                        entry.setCursor(Qt.CursorShape.ArrowCursor)
                        row.setProperty("editable", False)
                        row.setCursor(Qt.CursorShape.ArrowCursor)
                    else:
                        self.entries[field["field"]] = entry
                else:
                    self.combo_entries[field["field"]] = entry
                if field["validation"] == "non_negative_float":
                    entry.setPlaceholderText("Seconds")
                row_layout.addWidget(entry)
            rows_layout.addWidget(row)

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

    def _add_link_check(self, layout: QVBoxLayout, section: str) -> None:
        link_check = QCheckBox("Keep menu keys linked")
        link_check.setChecked(True)
        link_check.setToolTip("Linked keys follow menu bindings and cannot be edited separately.")
        link_check.toggled.connect(lambda _checked: self._sync_section_links(section))
        self.link_checks[section] = link_check
        layout.addWidget(link_check)

    def _sync_section_links(self, section: str) -> None:
        linked = self.link_checks[section].isChecked()
        for spec in BINDINGS:
            if spec.ui_section != section or not spec.linked_to:
                continue
            entry = self.entries[spec.field]
            if linked:
                if entry is self._active_entry:
                    self._finish_edit()
                entry.setText(self.entries[spec.linked_to].text())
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
        self._render_available_keys(state)
        self._set_status(
            "Choose your vanilla source files to continue." if state["fallback"] else "Allowed keys refreshed."
        )

    def _render_available_keys(self, state: dict[str, Any]) -> None:
        self.key_count.setText(f"{len(state['keys'])} KEYS")
        while self.keyboard_layout.count():
            item = self.keyboard_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        keys = state["keys"]
        placed: set[str] = set()
        for slots in KEYBOARD_ROWS:
            row_keys = [key for key in slots if key and key in keys]
            if row_keys:
                self.keyboard_layout.addWidget(KeycapRow(row_keys, slots))
                placed.update(row_keys)
        blocks = QWidget()
        block_layout = QHBoxLayout(blocks)
        block_layout.setContentsMargins(0, 0, 0, 0)
        block_layout.setSpacing(8)
        for title, rows in (
            ("Navigation", NAVIGATION_ROWS),
            ("Numpad", NUMPAD_ROWS),
            ("Mouse", (("mouseL", "mouseR"), ("mouseM", ""), ("mouseX1", "mouseX2"))),
        ):
            block_keys = {key for row in rows for key in row if key and key in keys}
            if not block_keys:
                continue
            block = QWidget()
            grid = QGridLayout(block)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(3)
            heading = QLabel(title)
            heading.setObjectName("helper-copy")
            grid.addWidget(heading, 0, 0, 1, len(rows[0]))
            for row_index, row in enumerate(rows):
                for column, key in enumerate(row):
                    if key not in block_keys:
                        continue
                    cap = QLabel(KEYCAP_LABELS.get(key, key.removeprefix("num")))
                    cap.setObjectName("keycap")
                    cap.setProperty("key", key)
                    cap.setToolTip(key)
                    cap.setTextFormat(Qt.TextFormat.PlainText)
                    cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    cap.setFixedSize(68 if key in MOUSE_KEYS else 36, 22)
                    grid.addWidget(cap, row_index + 1, column)
                grid.setRowMinimumHeight(row_index + 1, 22)
            block_layout.addWidget(block, 0, Qt.AlignmentFlag.AlignTop)
            placed.update(block_keys)
        if block_layout.count():
            block_layout.addStretch(1)
            self.keyboard_layout.addWidget(blocks)
        else:
            blocks.deleteLater()
        remaining = [key for key in keys if key not in placed]
        if remaining:
            self.keyboard_layout.addWidget(KeycapRow(remaining))
        self.keys_notice.setText(state["notice"])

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

    def _initialize_session(self) -> None:
        if not self.entries:
            self.remember_layout_check.setEnabled(False)
            return
        try:
            enabled, self._layout_path = self.service.load_session_preferences()
        except (OSError, UnicodeError, ValueError) as exc:
            self.remember_layout_check.setEnabled(False)
            self._session_suspended = True
            self._layout_feedback(f"Could not read session settings: {exc}", "error")
            return
        self.remember_layout_check.setChecked(enabled)
        self.remember_layout_check.toggled.connect(self._toggle_remember_layout)
        for entry in (*self.entries.values(), *self.combo_entries.values()):
            entry.textChanged.connect(self._session_changed)
        for check in self.link_checks.values():
            check.toggled.connect(self._session_changed)
        if not enabled:
            return
        try:
            bindings, links, missing, removed = self.service.load_layout(self.service.session_path)
        except FileNotFoundError:
            return
        except (OSError, UnicodeError, ValueError) as exc:
            self._session_suspended = True
            self._layout_feedback(
                f"Could not restore the previous session: {exc} "
                "Automatic saving is paused. Load a layout or reset defaults to resume.",
                "error", self.service.session_path,
            )
            return
        self._apply_layout(bindings, links)
        self._loaded_layout_feedback(
            "Previous session restored", missing, removed, self.service.session_path
        )

    def _persist_session_preferences(self, context: str = "") -> bool:
        if not self.remember_layout_check.isEnabled():
            self._layout_feedback(
                f"{context}Session settings are unavailable; they were not overwritten.", "error"
            )
            return False
        try:
            self.service.save_session_preferences(
                self.remember_layout_check.isChecked(), self._layout_path
            )
        except (OSError, UnicodeError) as exc:
            self._layout_feedback(f"{context}Could not save session settings: {exc}", "error")
            return False
        return True

    def _toggle_remember_layout(self, enabled: bool) -> None:
        self._finish_edit()
        if not self._persist_session_preferences():
            with QSignalBlocker(self.remember_layout_check):
                self.remember_layout_check.setChecked(not enabled)
            return
        self._session_timer.stop()
        if enabled:
            self._session_changed()

    def _session_changed(self, *_args: str | bool) -> None:
        if self._applying_layout:
            return
        self._session_dirty = True
        self._queue_session_save()

    def _queue_session_save(self) -> None:
        if (
            self._session_dirty and self.remember_layout_check.isChecked()
            and not self._session_suspended and self._active_entry is None
        ):
            self._session_timer.start()

    def _save_session_snapshot(self) -> bool:
        if (
            not self._session_dirty or not self.remember_layout_check.isChecked()
            or self._session_suspended or self._active_entry is not None
        ):
            return True
        try:
            os.makedirs(self.service.settings_dir, exist_ok=True)
            self.service.save_layout(
                self.service.session_path, self._layout_bindings(),
                {section: check.isChecked() for section, check in self.link_checks.items()},
            )
        except (OSError, UnicodeError) as exc:
            self._session_save_error = f"Could not automatically save the session: {exc}"
            self._layout_feedback(self._session_save_error, "error")
            return False
        self._session_dirty = False
        if self._session_save_error and self.layout_status.text() == self._session_save_error:
            self._layout_feedback("Session saved automatically.", "success", self.service.session_path)
        self._session_save_error = ""
        return True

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
            self._session_dirty = False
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
        self._persist_session_preferences("Layout saved. ")

    def _load_layout(self) -> None:
        self._finish_edit()
        path, _ = QFileDialog.getOpenFileName(
            self, "Load key layout", self._layout_path or self.service.base_dir, "JSON files (*.json)"
        )
        if not path:
            return
        try:
            bindings, links, missing, removed_settings = self.service.load_layout(path)
        except (OSError, UnicodeError, ValueError) as exc:
            self._layout_error(f"Could not load layout: {exc}")
            return
        self._apply_layout(bindings, links)
        self._layout_path = path
        self._loaded_layout_feedback(f"Layout loaded: {os.path.basename(path)}", missing, removed_settings, path)
        self._persist_session_preferences("Layout loaded. ")
        self._session_suspended = False
        self._session_changed()

    def _loaded_layout_feedback(self, message: str, missing: int, removed: bool, path: str) -> None:
        if missing:
            message += f" ({missing} missing settings initialized from defaults or menu links.)"
        if removed:
            message += " Removed settings were ignored."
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
            {field: value.split() if field in self.combo_entries else value
             for field, value in DEFAULTS.items()},
            {section: True for section in self.link_checks},
        )
        was_suspended = self._session_suspended
        self._session_suspended = False
        self._session_changed()
        if was_suspended and self.remember_layout_check.isChecked():
            self._layout_feedback("Automatic session saving resumed.", "success")
        self._set_status("Default bindings restored.")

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
