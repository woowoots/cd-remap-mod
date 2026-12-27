from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QBoxLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QSizePolicy, QToolButton, QVBoxLayout, QWidget

from rebind_core.types import ValidationType
from rebind_core.ui_sections import UI_CONTEXT_SECTIONS

from .ui_state import BindingField, BindingSection


@dataclass
class SectionBuilderContext:
    layout: QVBoxLayout
    entries: dict[str, QLineEdit]
    reference_entries: dict[str, QLineEdit]
    combo_entries: dict[str, QLineEdit]
    context_toggles: list[QToolButton]
    add_navigation_item: Callable[[str, QWidget], None]
    add_link_check: Callable[[QBoxLayout, str], None]
    section_toggled: Callable[[bool], None]
    reset_category: Callable[[str, tuple[str, ...]], None]


def _alternative_note(fields: list[BindingField]) -> QLabel:
    note = "Key 1 or Key 2 may be left blank; keep at least one set."
    if any(field["validation"] == ValidationType.KEY_COMBO.value for field in fields):
        note += " To disable Key 1, clear both combo fields."
    label = QLabel(note)
    label.setObjectName("category-description")
    label.setWordWrap(True)
    return label


def append_section(context: SectionBuilderContext, section: BindingSection) -> None:
    title = section["title"]
    rows_layout = context.layout
    if title in UI_CONTEXT_SECTIONS:
        category = QToolButton()
        category.setObjectName("category-toggle")
        category.setCursor(Qt.CursorShape.PointingHandCursor)
        category.setText(title)
        category.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        category.setArrowType(Qt.ArrowType.RightArrow)
        category.setCheckable(True)
        category.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        context.context_toggles.append(category)
        context.layout.addWidget(category)
        rows = QWidget()
        rows_layout = QVBoxLayout(rows)
        rows_layout.setContentsMargins(0, 0, 0, 0)
        rows_layout.setSpacing(0)
        rows.setVisible(False)
        context.layout.addWidget(rows)
        category.toggled.connect(rows.setVisible)
        category.toggled.connect(
            lambda expanded, button=category: button.setArrowType(
                Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
            )
        )
        category.toggled.connect(context.section_toggled)
        context.add_navigation_item(title, category)
        has_link_check = any(
            field["linked_to"] and field["link_section"] == title
            for field in section["fields"]
        )
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(0)
        alternatives = [
            field for field in section["fields"]
            if not field["group"] and field["alternative_group"]
        ]
        alternative_note = _alternative_note(alternatives) if alternatives else None
        if has_link_check:
            context.add_link_check(header, title)
            header.addStretch(1)
        if section["description"]:
            description = QLabel(section["description"])
            description.setObjectName("category-description")
            description.setWordWrap(True)
            if not has_link_check:
                header.addWidget(description, 1)
        elif not has_link_check:
            if alternative_note is not None:
                header.addWidget(alternative_note, 1)
            else:
                header.addStretch(1)
        reset = QToolButton()
        reset.setObjectName("category-reset")
        reset.setText("Reset category to defaults")
        reset.setAccessibleName(f"Reset {title} to defaults")
        reset.setToolTip("Reset this category's independent keys; linked keys keep following their menu keys.")
        reset.setCursor(Qt.CursorShape.PointingHandCursor)
        fields = tuple(field["field"] for field in section["fields"] if not field["reference_to"])
        reset.clicked.connect(
            lambda _checked, category=title, category_fields=fields:
            context.reset_category(category, category_fields)
        )
        header.addWidget(reset, alignment=Qt.AlignmentFlag.AlignVCenter)
        rows_layout.addLayout(header)
        if has_link_check and section["description"]:
            rows_layout.addWidget(description)
        if alternative_note is not None and (has_link_check or section["description"]):
            rows_layout.addWidget(alternative_note)
    else:
        category_label = QLabel(f"◇   {title}")
        category_label.setObjectName("category-heading")
        category_label.setWordWrap(True)
        category_label.setToolTip(section["description"])
        context.layout.addWidget(category_label)
        context.add_navigation_item(title, category_label)
    _append_rows(context, section, rows_layout)


def _append_rows(
    context: SectionBuilderContext, section: BindingSection, rows_layout: QVBoxLayout
) -> None:
    title = section["title"]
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
            if alternatives and (title not in UI_CONTEXT_SECTIONS or field["group"]):
                rows_layout.addWidget(_alternative_note(alternatives))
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
                context.add_link_check(rows_layout, link_section)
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
            entry.setFixedWidth(94)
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
            fixed = bool(field["fixed_key"]) and (not is_combo or index == 1)
            if fixed:
                entry.setEnabled(False)
                entry.setCursor(Qt.CursorShape.ArrowCursor)
                entry.setToolTip("This key is fixed.")
                if not is_combo:
                    row.setProperty("editable", False)
                    row.setCursor(Qt.CursorShape.ArrowCursor)
            if not index:
                name.setBuddy(entry)
                if field["reference_to"]:
                    context.reference_entries[field["field"]] = entry
                    entry.setEnabled(False)
                    entry.setCursor(Qt.CursorShape.ArrowCursor)
                    row.setProperty("editable", False)
                    row.setCursor(Qt.CursorShape.ArrowCursor)
                else:
                    context.entries[field["field"]] = entry
            else:
                context.combo_entries[field["field"]] = entry
            if field["validation"] == "non_negative_float":
                entry.setPlaceholderText("Seconds")
            row_layout.addWidget(entry)
        rows_layout.addWidget(row)
