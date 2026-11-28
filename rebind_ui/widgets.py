import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)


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


class GeneratedDialog(QDialog):
    def __init__(self, parent: QWidget, files: list[str]) -> None:
        super().__init__(parent)
        self.setObjectName("generated-dialog")
        self.setWindowTitle("Files generated")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        title = QLabel("Your mod files are ready")
        title.setObjectName("dialog-title")
        layout.addWidget(title)
        layout.addWidget(QLabel("These two files were generated:"))
        for path in files:
            filename = QLabel(os.path.basename(path))
            filename.setObjectName("dialog-filename")
            filename.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(filename)
        folder_title = QLabel("Saved in:")
        folder_title.setObjectName("dialog-folder-title")
        layout.addWidget(folder_title)
        folder = QLabel(os.path.dirname(files[0]))
        folder.setObjectName("dialog-folder")
        folder.setTextFormat(Qt.TextFormat.PlainText)
        folder.setWordWrap(True)
        folder.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(folder)
        note = QLabel("Generating again will overwrite these files.")
        note.setObjectName("helper-copy")
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        close = QPushButton("OK")
        close.setObjectName("primary-button")
        close.clicked.connect(self.accept)
        buttons.addWidget(close)
        layout.addLayout(buttons)
