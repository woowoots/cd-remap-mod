
import os
import sys
from collections import defaultdict
from typing import Any

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QFocusEvent, QKeyEvent, QMouseEvent, QResizeEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from rebind_core.engine import generate_rebind_outputs
from rebind_core.models import (
    DEFAULTS, KEY_RULE_SPECS, SECTION_BARBER, SECTION_CURSOR,
    SECTION_HOUSING, SECTION_TRADE, ValidationType,
)
from rebind_core.parser import get_customizable_key_rows, get_customizable_keys, normalize_user_key
from rebind_core.validation import validate_values


OUTPUT_DIR_SEGMENTS = ("Movement_keys_rebind", "files", "0012", "ui")
FALLBACK_AVAILABLE_KEYS = ["a", "d", "s", "w"]
FALLBACK_AVAILABLE_ROWS = ["a d s w"]
SECTION_DESCRIPTIONS = {
    "Movement keys": "Keep these four keys unique and separate from other groups.",
    "Menu navigation": "Left and right must be different. These may overlap menu actions.",
    "Menu navigation 2": "Keep these unique and separate from the other key groups.",
    "Menu action keys": "Each slot must be unique. Actions may overlap menu navigation.",
    "Roll/Evade": "These keys must be different and cannot overlap isolated groups.",
    "Axiom Force": "Set the hold duration in seconds. Use 0 to disable the hold.",
    "Enter game": "Keyboard key used to continue from title and start-game prompts.",
    SECTION_CURSOR: "Key 1 is a simultaneous combo; Key 2 is an alternative single key. Generic 'shift' is supported for the combo.",
    SECTION_HOUSING: "Housing demolition, ceiling visibility, and floor selection.",
    SECTION_TRADE: "Transfer items and choose the transfer modifier. Generic 'shift' is supported.",
    SECTION_BARBER: "Toggle focused customization at the barber.",
}

KEYBOARD_ROWS = (
    ("escape", "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12"),
    ("`", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "+", "backspace"),
    ("tab", "q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "[", "]", "\\"),
    ("caps", "a", "s", "d", "f", "g", "h", "j", "k", "l", ";", '"', "enter"),
    ("lshift", "z", "x", "c", "v", "b", "n", "m", ",", ".", "/", "rshift"),
    ("ctrl", "alt", "space", "rctrl"),
)
NAVIGATION_ROWS = (
    ("insert", "home", "pageup"),
    ("delete", "end", "pagedown"),
    ("", "", ""),
    ("", "up", ""),
    ("left", "down", "right"),
)
NUMPAD_ROWS = (
    ("num/", "num*", "num-", "num+"),
    ("num7", "num8", "num9", ""),
    ("num4", "num5", "num6", ""),
    ("num1", "num2", "num3", ""),
    ("num0", "", "num.", ""),
)
MOUSE_KEYS = ("mouseL", "mouseR", "mouseM", "mouseX1", "mouseX2")
KEYCAP_LABELS = {
    "escape": "Esc", "backspace": "Bksp", "lshift": "Shift", "rshift": "Shift",
    "rctrl": "Ctrl", "pageup": "PgUp", "pagedown": "PgDn", "insert": "Ins",
    "delete": "Del", "space": "Space",
}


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
        for spec in KEY_RULE_SPECS:
            grouped_specs[spec.ui_section].append(
                {
                    "field": spec.field,
                    "label": spec.ui_label,
                    "default": DEFAULTS[spec.field],
                    "validation": spec.validation.value,
                }
            )

        sections = [
            {
                "title": title,
                "description": SECTION_DESCRIPTIONS.get(title, ""),
                "fields": fields,
            }
            for title, fields in grouped_specs.items()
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

    def generate(
        self,
        values: dict[str, str],
        inputmap_path: str,
        inputmap_common_path: str,
    ) -> dict[str, Any]:
        if not isinstance(values, dict):
            return {"ok": False, "error": "Key bindings were not received correctly."}

        normalized_values: dict[str, str] = {}
        for spec in KEY_RULE_SPECS:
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

        key_values = {spec.field: normalized_values[spec.field] for spec in KEY_RULE_SPECS}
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


class KeycapRow(QWidget):

    def __init__(self, keys: list[str], slots: tuple[str, ...] | None = None) -> None:
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.keycaps: list[QLabel] = []
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(3)
        column = 0
        for key in slots if slots is not None else keys:
            span = 2 if slots is not None and len(slots) <= 6 else 1
            if key == "space":
                span = 4
            if key not in keys:
                self.grid.addWidget(QWidget(), 0, column, 1, span)
                column += span
                continue
            cap = QLabel(KEYCAP_LABELS.get(key, key))
            cap.setObjectName("keycap")
            cap.setProperty("key", key)
            cap.setToolTip(key)
            cap.setTextFormat(Qt.TextFormat.PlainText)
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap.setFixedHeight(22)
            cap.setMinimumWidth(0)
            cap.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            self.keycaps.append(cap)
            if slots is not None:
                self.grid.addWidget(cap, 0, column, 1, span)
                column += span
        self.fixed_slots = slots is not None
        if self.fixed_slots:
            for column in range(14):
                self.grid.setColumnStretch(column, 1)
            self.setFixedHeight(22)
        else:
            self._reflow()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._reflow()

    def _reflow(self) -> None:
        if self.fixed_slots:
            return
        columns = max(1, min(len(self.keycaps), (self.width() + 3) // 42))
        if columns == self.columns:
            return
        for column in range(self.columns):
            self.grid.setColumnStretch(column, 0)
        while self.grid.count():
            self.grid.takeAt(0)
        for index, cap in enumerate(self.keycaps):
            self.grid.addWidget(cap, index // columns, index % columns)
        for column in range(columns):
            self.grid.setColumnStretch(column, 1)
        self.columns = columns
        rows = (len(self.keycaps) + columns - 1) // columns
        self.setFixedHeight(max(0, rows * 25 - 3))


class RebindWindow(QMainWindow):

    def __init__(self, service: RebindService) -> None:
        super().__init__()
        self.service = service
        self.entries: dict[str, QLineEdit] = {}
        self.combo_entries: dict[str, QLineEdit] = {}
        self._active_entry: QLineEdit | None = None
        self._original_value = ""
        self.setWindowTitle("Crimson Desert Key Rebind")
        self.setMinimumSize(460, 480)
        self.resize(760, 900)
        self.setStyleSheet(_STYLESHEET)
        self._build_ui()
        self._load_initial_state()
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if isinstance(watched, QWidget):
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
        if entry is not self._active_entry:
            self._finish_edit()
            self._active_entry = entry
            self._original_value = entry.text()
            entry.setReadOnly(False)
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
        entry.deselect()
        self._set_row_active(entry, False)
        entry.clearFocus()

    @staticmethod
    def _set_row_active(entry: QLineEdit, active: bool) -> None:
        row = entry.parentWidget()
        row.setProperty("active", active)
        row.style().unpolish(row)
        row.style().polish(row)
        row.update()

    def _build_ui(self) -> None:
        scroll = QScrollArea()
        scroll.setObjectName("app-scroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.setCentralWidget(scroll)

        content = QWidget()
        content.setObjectName("page")
        content.setMaximumWidth(740)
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
        topbar.addWidget(self._badge("LOCAL DESKTOP TOOL"))
        layout.addLayout(topbar)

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

    @staticmethod
    def _badge(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("badge")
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
            self._append_section(section)

        self._render_available_keys(state["available"])
        self._set_status(
            "Ready to configure." if not state["available"]["fallback"] else "Choose your vanilla source files to continue."
        )

    def _append_section(self, section: dict[str, Any]) -> None:
        category = QLabel(f"◇   {section['title']}")
        category.setObjectName("category-heading")
        category.setWordWrap(True)
        category.setToolTip(section["description"])
        self.bindings_layout.addWidget(category)
        for field in section["fields"]:
            row = QFrame()
            row.setObjectName("binding-row")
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
                entry.setReadOnly(True)
                entry.setAlignment(Qt.AlignmentFlag.AlignCenter)
                entry.setProperty("field", field["field"])
                entry.setFixedWidth(54 if is_combo else 94)
                entry.setAccessibleName(
                    f"{field['label']} key {index + 1}" if is_combo else field["label"]
                )
                entry.setToolTip(section["description"])
                if not index:
                    name.setBuddy(entry)
                    self.entries[field["field"]] = entry
                else:
                    self.combo_entries[field["field"]] = entry
                if field["validation"] == "non_negative_float":
                    entry.setPlaceholderText("Seconds")
                row_layout.addWidget(entry)
            self.bindings_layout.addWidget(row)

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

    def _reset_defaults(self) -> None:
        self._finish_edit()
        for field, value in DEFAULTS.items():
            if field in self.entries:
                if field in self.combo_entries:
                    first, second = value.split()
                    self.entries[field].setText(first)
                    self.combo_entries[field].setText(second)
                else:
                    self.entries[field].setText(value)
        self._set_status("Default bindings restored.")

    def _generate(self) -> None:
        self._finish_edit()
        values = self._binding_values()
        self.generate_button.setEnabled(False)
        self._set_status("Validating bindings and generating files…")
        QApplication.processEvents()
        try:
            result = self.service.generate(
                values,
                self.inputmap_path["input"].text(),
                self.inputmap_common_path["input"].text(),
            )
        except (OSError, UnicodeError) as exc:
            self._set_status(f"Generation failed: {exc}", "error")
            return
        finally:
            self.generate_button.setEnabled(True)

        if not result["ok"]:
            self._set_status(result["error"], "error")
            return
        self._set_status(
            f"Generated {result['files'][0]} and {result['files'][1]}. Run again to overwrite.",
            "success",
        )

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


_STYLESHEET = """
QMainWindow, QWidget#page { background: #d4cfc5; color: #39352e; }
QScrollArea#app-scroll { border: 0; background: #d4cfc5; }
QLabel { background: transparent; }
QLabel#brand-mark {
    min-width: 40px; max-width: 40px; min-height: 40px; max-height: 40px;
    border: 1px solid #c9c0b1; border-radius: 11px; background: #ded9cf;
    color: #985b48; font-size: 15px; font-weight: 800; qproperty-alignment: AlignCenter;
}
QLabel#brand-title { color: #39352e; font-size: 12px; font-weight: 750; letter-spacing: 1px; }
QLabel#badge {
    padding: 7px 11px; border: 1px solid #c9c0b1; border-radius: 12px;
    background: #ded9cf; color: #6b6051; font-size: 10px; font-weight: 700;
}
QLabel#eyebrow { color: #786b58; font-size: 10px; font-weight: 750; letter-spacing: 1px; }
QLabel#muted-copy { color: #6b6051; font-size: 12px; }
QLabel#section-heading { color: #39352e; font-size: 20px; font-weight: 720; }
QFrame#card { border: 1px solid #c9c0b1; border-radius: 9px; background: #ded9cf; }
QLabel#card-heading { color: #39352e; font-size: 14px; font-weight: 720; }
QLabel#key-count {
    color: #6b6051; font-size: 10px; font-weight: 700; padding: 4px 8px;
}
QFrame#keyboard-preview {
    border: 1px solid #c9c0b1; border-radius: 7px; background: #ded9cf;
}
QLabel#keycap {
    border: 1px solid #a99d8a; border-bottom: 2px solid #8e7e65;
    border-radius: 4px; background: #beb5a5; color: #39352e;
    font-family: Menlo, Consolas, monospace; font-size: 12px;
}
QToolButton#keys-toggle {
    padding: 6px 4px; border: 0; background: transparent;
    color: #594e40; font-size: 13px; font-weight: 600;
}
QToolButton#keys-toggle:hover { color: #804b3b; }
QLabel#helper-copy { color: #6b6051; font-size: 11px; }
QLabel#field-label { color: #594e40; font-size: 12px; font-weight: 650; }
QLineEdit {
    min-height: 36px; padding: 0 10px; border: 1px solid #a69780;
    border-radius: 6px; background: #ded9cf; color: #39352e; font-size: 12px;
}
QLineEdit#key-input {
    min-height: 24px; max-height: 24px; padding: 0 6px;
    border: 1px solid #a69780; border-radius: 6px;
    background: #ded9cf; font-family: Menlo, Consolas, monospace;
    font-size: 13px; font-weight: 700;
}
QLineEdit:focus, QLineEdit#key-input:focus {
    border: 2px solid #a57867; background: #e3ded4;
}
QPushButton {
    min-height: 36px; padding: 0 12px; border: 1px solid #d2c5ac;
    border-radius: 7px; background: #ded9cf; color: #594e40; font-size: 12px; font-weight: 700;
}
QPushButton:hover { border-color: #bcac90; background: #d7d1c6; }
QPushButton#quiet-button { min-height: 34px; padding: 0 11px; }
QPushButton#primary-button {
    min-height: 44px; padding: 0 16px; border: 0; border-radius: 8px;
    background: #985b48; color: #f1ece3; font-size: 13px; font-weight: 750;
}
QPushButton#primary-button:hover { background: #804b3b; }
QPushButton#primary-button:disabled { background: #b2988c; }
QFrame#binding-list { border: 1px solid #c9c0b1; border-radius: 8px; background: #ded9cf; }
QLabel#category-heading {
    padding: 9px 16px; background: #6d6253; color: #f1ece3;
    font-size: 13px; font-weight: 700;
}
QFrame#binding-row { background: #ded9cf; border: 0; border-bottom: 1px solid #d0c8ba; }
QFrame#binding-row:hover { background: #d7d1c6; }
QFrame#binding-row[active="true"] { background: #e3ded4; }
QLabel#binding-name { color: #39352e; font-size: 13px; font-weight: 600; }
QLabel#combo-separator { color: #594e40; font-size: 13px; font-weight: 700; }
QLabel#status { color: #6b6051; font-size: 12px; }
QLabel#status[kind="success"] { color: #2a8062; }
QLabel#status[kind="error"] { color: #ae4239; }
QScrollBar:vertical { width: 10px; margin: 0; background: transparent; }
QScrollBar::handle:vertical { min-height: 24px; border-radius: 4px; background: #c7b89d; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 10px; margin: 0; background: transparent; }
QScrollBar::handle:horizontal { min-width: 24px; border-radius: 4px; background: #c7b89d; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
"""


def run_gui() -> None:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Crimson Desert Key Rebind")
    app.setStyle("Fusion")
    window = RebindWindow(RebindService())
    window.show()
    app.exec()
