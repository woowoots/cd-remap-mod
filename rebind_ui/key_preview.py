from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .widgets import (
    KEYBOARD_ROWS, KEYCAP_LABELS, MOUSE_KEYS, NAVIGATION_ROWS, NUMPAD_ROWS, KeycapRow,
)


def render_available_keys(
    layout: QVBoxLayout, count: QLabel, notice: QLabel, state: dict[str, Any]
) -> None:
    count.setText(f"{len(state['keys'])} KEYS")
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()
            widget.deleteLater()
    keys = state["keys"]
    placed: set[str] = set()
    for slots in KEYBOARD_ROWS:
        row_keys = [key for key in slots if key and key in keys]
        if row_keys:
            layout.addWidget(KeycapRow(row_keys, slots))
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
        layout.addWidget(blocks)
    else:
        blocks.deleteLater()
    remaining = [key for key in keys if key not in placed]
    if remaining:
        layout.addWidget(KeycapRow(remaining))
    notice.setText(state["notice"])
