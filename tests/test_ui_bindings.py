import os
import json
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QCheckBox, QDialog, QFrame, QLabel, QMessageBox, QStyle, QStyleOptionFrame, QToolButton
from rebind_core.rule_catalog import BINDINGS, DEFAULTS
from rebind_core.ui_sections import UI_SECTION_HOUSING, UI_SECTION_PHOTO_MODE, UI_SECTION_REMOTE_CONTROL
from rebind_ui.app import RebindWindow
from rebind_ui.service import MINIGAME_UI_SUBGROUPS, UI_CONTEXT_SECTIONS, UI_SECTION_MINIGAMES, RebindService
from rebind_ui.widgets import GeneratedDialog
from test_support import SOURCES, input_block, UiTestCase


class ContextBindingUiTests(UiTestCase):
    def test_available_key_preview_rebuilds_for_source_changes(self) -> None:
        def shown_keys() -> set[str]:
            layout = self.window.keyboard_layout
            return {
                label.property("key")
                for index in range(layout.count())
                for label in layout.itemAt(index).widget().findChildren(QLabel, "keycap")
            }

        self.window.inputmap_path["input"].setText("")
        self.window._refresh_available_keys()
        self.assertEqual(shown_keys(), {"w", "a", "s", "d", "shift"})
        self.assertEqual(self.window.key_count.text(), "5 KEYS")
        self.assertIn("Select inputmap.xml", self.window.keys_notice.text())

        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window._refresh_available_keys()
        self.assertTrue({"w", "a", "s", "d", "shift", "mouseX1", "pageup"} <= shown_keys())
        self.assertIn("usable keys loaded", self.window.keys_notice.text())

    def test_link_toggle_syncs_and_disables_only_linked_fields(self) -> None:
        linked = self.window.entries["pinball_left"]
        independent = self.window.entries["pinball_right"]
        check = self.window.link_checks["Pinball"]
        self.assertTrue(check.isChecked())
        self.assertFalse(linked.isEnabled())
        self.assertTrue(independent.isEnabled())
        self.window._begin_edit(linked)
        self.assertIsNone(self.window._active_entry)
        self.window.entries["menu_left2"].setText("v")
        self.assertEqual(linked.text(), "v")
        check.setChecked(False)
        self.assertTrue(linked.isEnabled())
        linked.setText("b")
        self.window.entries["menu_left2"].setText("n")
        self.assertEqual(linked.text(), "b")
        check.setChecked(True)
        self.assertFalse(linked.isEnabled())
        self.assertEqual(linked.text(), "n")
        self.window._reset_defaults()
        self.assertTrue(check.isChecked())
        self.assertEqual(linked.text(), "z")

    def test_photo_mode_navigation_links_can_be_disabled(self) -> None:
        check = self.window.link_checks[UI_SECTION_PHOTO_MODE]
        self.assertTrue(check.isChecked())
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "e")
        self.assertEqual(self.window.entries["photo_fov_down"].text(), "q")
        self.assertEqual(self.window.entries["photo_previous_option"].text(), "z")
        self.assertEqual(self.window.entries["photo_next_option"].text(), "c")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "t")
        self.assertEqual(self.window.entries["photo_capture"].text(), "r")
        for field in (
            "photo_hide_ui",
            "photo_capture",
            "photo_fov_up", "photo_fov_down",
            "photo_previous_option", "photo_next_option",
        ):
            self.assertFalse(self.window.entries[field].isEnabled())

        self.window.entries["slot5"].setText("f6")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "f6")
        self.window.entries["slot3"].setText("f6")
        self.assertEqual(self.window.entries["photo_capture"].text(), "f6")
        self.window.entries["menu_right"].setText("f2")
        self.window.entries["menu_left"].setText("f3")
        self.window.entries["menu_left2"].setText("f4")
        self.window.entries["menu_right2"].setText("f5")
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "f2")
        self.assertEqual(self.window.entries["photo_fov_down"].text(), "f3")
        self.assertEqual(self.window.entries["photo_previous_option"].text(), "f4")
        self.assertEqual(self.window.entries["photo_next_option"].text(), "f5")

        check.setChecked(False)
        self.window.entries["photo_hide_ui"].setText("f10")
        self.window.entries["photo_capture"].setText("f7")
        self.assertTrue(self.window.entries["photo_fov_up"].isEnabled())
        self.window.entries["photo_fov_up"].setText("f6")
        self.window.entries["menu_right"].setText("f7")
        self.window.entries["slot5"].setText("f11")
        self.assertEqual(self.window.entries["photo_hide_ui"].text(), "f10")
        self.window.entries["slot3"].setText("f8")
        self.assertEqual(self.window.entries["photo_capture"].text(), "f7")
        self.assertEqual(self.window.entries["photo_fov_up"].text(), "f6")

    def test_photo_uniqueness_uses_linked_or_independent_values(self) -> None:
        self.window.entries["menu_left"].setText("t")
        self.assertEqual(self.window.entries["photo_fov_down"].text(), "t")
        self.window._generate()
        self.assertIn("Photo Mode controls must be unique", self.window.status_label.text())

        self.window.link_checks[UI_SECTION_PHOTO_MODE].setChecked(False)
        self.window.entries["photo_fov_down"].setText("v")
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result)

    def test_milking_uniqueness_respects_menu_link_toggle(self) -> None:
        check = self.window.link_checks["Milking cow"]
        check.setChecked(False)
        self.window.entries["milking_right"].setText(self.window.entries["milking_left"].text())
        self.window._generate()
        self.assertIn("Milking cow controls must be unique", self.window.status_label.text())

        check.setChecked(True)
        self.assertEqual(self.window.entries["milking_right"].text(), self.window.entries["menu_right2"].text())
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result)

    def test_card_call_reference_uses_shared_start_for_uniqueness(self) -> None:
        self.window.entries["minigame_start"].setText("f2")
        self.window.entries["card_raise"].setText("f2")
        self.assertEqual(self.window.reference_entries["card_call"].text(), "f2")
        self.window._generate()
        self.assertIn("Card controls must be unique", self.window.status_label.text())

    def test_success_popup_preserves_scroll_and_writes_files(self) -> None:
        self.window.show()
        self.app.processEvents()
        scrollbar = self.window.scroll.verticalScrollBar()
        self.assertGreater(scrollbar.maximum(), 0)
        scrollbar.setValue(scrollbar.maximum() // 2)
        original_position = scrollbar.value()
        with patch.object(GeneratedDialog, "exec", return_value=QDialog.DialogCode.Accepted) as popup:
            self.window._generate()
        self.app.processEvents()
        popup.assert_called_once()
        self.assertEqual(scrollbar.value(), original_position)
        output = Path(self.directory.name) / "Movement_keys_rebind/files/0012/ui"
        self.assertTrue((output / "inputmap.xml").is_file())
        self.assertTrue((output / "inputmap_common.xml").is_file())

    def test_unlinked_category_generates_independent_keys(self) -> None:
        self.window.entries["menu_left2"].setText("v")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("b")
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result.get("error"))
        common = Path(result["files"][1]).read_text(encoding="utf-8")
        self.assertIn('Key="b"', input_block(common, "GimmickInput_PinballLeftDownOnce"))
        self.assertIn('Key="b"', input_block(common, "GimmickInput_PinballLeftRelease"))
        self.assertIn('Key="v"', input_block(common, "MilkingCowLTDownOnce"))

    def test_barber_menu_links_and_independent_dye_controls(self) -> None:
        self.window.entries["slot1"].setText("v")
        self.window.entries["slot2"].setText("b")
        check = self.window.link_checks["Barber"]
        self.assertTrue(check.isChecked())
        self.assertEqual(self.window.entries["barber_previous_option"].text(), "v")
        self.assertEqual(self.window.entries["barber_next_option"].text(), "b")
        self.assertEqual(self.window.entries["barber_equipment_condition"].text(), "b")
        self.assertFalse(self.window.entries["barber_previous_option"].isEnabled())
        self.assertTrue(self.window.entries["barber_focus"].isEnabled())
        self.assertTrue(self.window.entries["barber_rollback"].isEnabled())
        linked_result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(linked_result["ok"], linked_result.get("error"))
        linked_common = Path(linked_result["files"][1]).read_text(encoding="utf-8")
        for name, key in (
            ("DyeChangePreOption", "v"),
            ("DyeChangeNextOption", "b"),
            ("DyeViewEquipmentConditionSetRB", "b"),
        ):
            with self.subTest(linked=name):
                self.assertIn(f'Key="{key}"', input_block(linked_common, name))

        check.setChecked(False)
        self.window.entries["barber_previous_option"].setText("f2")
        self.window.entries["barber_action_x"].setText("f3")
        self.window.entries["barber_focus"].setText("f4")
        self.window.entries["barber_rollback"].setText("f5")
        self.window.entries["barber_rotation"].setText("alt")
        for field, key in (
            ("barber_guide_left", "f6"), ("barber_guide_right", "f7"),
            ("barber_confirm", "enter"), ("barber_action_y", "f8"),
            ("barber_equipment_focus", "f9"), ("barber_equipment_condition", "f10"),
            ("barber_next_option", "f11"), ("barber_cancel", "tab"),
        ):
            self.window.entries[field].setText(key)
        result = self.window.service.generate(
            self.window._binding_values(),
            str(SOURCES / "inputmap.xml"),
            str(SOURCES / "inputmap_common.xml"),
        )
        self.assertTrue(result["ok"], result.get("error"))
        common = Path(result["files"][1]).read_text(encoding="utf-8")
        for name, key in (
            ("DyeChangePreOption", "f2"),
            ("DyeViewInteractionX", "f3"),
            ("BarberToggleShowOnlyFocusCustomizing", "f4"),
            ("DyeViewRollBack", "f5"),
            ("DyeEnableCharacterRotation", "alt"),
            ("DyeViewSelectKeyGuideDpadLeft", "f6"),
            ("DyeViewSelectKeyGuideDpadRight", "f7"),
            ("DyeViewConfirm", "enter"),
            ("DyeViewInteractionY", "f8"),
            ("DyeViewEquipmentFocusToggleRS", "f9"),
            ("DyeViewEquipmentConditionSetRB", "f10"),
            ("DyeChangeNextOption", "f11"),
            ("DyeViewCancel", "tab"),
        ):
            with self.subTest(name=name):
                block = input_block(common, name)
                self.assertIn(f'<KeyboardMouse Key="{key}" Method="downonce"/>', block)
                self.assertIn(f'<KeyboardMouse Key="{key}" Method="release"/>', block)
        self.assertIn('Key="buttonLT"', input_block(common, "DyeChangePreOption"))
        self.assertIn('Key="mouseX1"', input_block(common, "DyeViewMouseCancel"))
        self.assertIn('Key="mouseWheel"', input_block(common, "DyeMouseDragCameraDistance"))
        self.assertIn('Key="mouseMove"', input_block(common, "DyeViewRightStick"))
        self.assertIn('Key="a"', input_block(common, "DyeChangePrevCharacter"))

        check.setChecked(True)
        self.assertEqual(self.window.entries["barber_previous_option"].text(), "v")
        self.assertEqual(self.window.entries["barber_focus"].text(), "f4")
        self.assertEqual(self.window.entries["barber_rollback"].text(), "f5")

    def test_context_sections_expand_and_collapse(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
        )
        check = self.window.link_checks["Pinball"]
        self.assertFalse(check.isVisible())
        toggle.click()
        self.assertTrue(check.isVisible())
        toggle.click()
        self.assertFalse(check.isVisible())

    def test_category_reset_confirms_and_preserves_links_and_other_categories(self) -> None:
        self.window.show()
        self.window.remember_layout_check.setChecked(True)
        toggle = next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_MINIGAMES
        )
        toggle.setChecked(True)
        self.app.processEvents()
        reset = next(
            button for button in self.window.findChildren(QToolButton, "category-reset")
            if button.accessibleName() == "Reset Minigames to defaults"
        )
        self.assertTrue(reset.isVisible())
        self.window.entries["slot2"].setText("f2")
        self.window.entries["menu_left2"].setText("f3")
        self.window.link_checks["Pinball"].setChecked(False)
        self.window.entries["pinball_left"].setText("f4")
        self.window.entries["minigame_start"].setText("f5")
        self.window.entries["card_raise"].setText("f6")
        self.window.entries["housing_wall"].setText("f7")
        before = self.window._layout_bindings()
        links = {name: check.isChecked() for name, check in self.window.link_checks.items()}

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            reset.click()
        self.assertEqual(self.window._layout_bindings(), before)

        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            reset.click()
        self.assertEqual(self.window.entries["pinball_left"].text(), DEFAULTS["pinball_left"])
        self.assertEqual(self.window.entries["minigame_start"].text(), DEFAULTS["minigame_start"])
        self.assertEqual(self.window.entries["card_raise"].text(), DEFAULTS["card_raise"])
        self.assertEqual(self.window.entries["milking_left"].text(), "f3")
        self.assertEqual(self.window.reference_entries["rock_paper_start_rock"].text(), "f2")
        self.assertEqual(self.window.reference_entries["card_call"].text(), DEFAULTS["minigame_start"])
        self.assertEqual(self.window.entries["housing_wall"].text(), "f7")
        self.assertEqual(
            {name: check.isChecked() for name, check in self.window.link_checks.items()}, links
        )
        self.assertTrue(self.window._save_session_snapshot())
        saved = json.loads(Path(self.window.service.session_path).read_text())
        self.assertEqual(saved["bindings"]["pinball_left"], DEFAULTS["pinball_left"])
        self.assertFalse(saved["linked_categories"]["Pinball"])

    def test_category_reset_restores_both_combo_keys(self) -> None:
        self.window.show()
        toggle = next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_REMOTE_CONTROL
        )
        toggle.setChecked(True)
        self.app.processEvents()
        self.window.entries["remote_precision"].setText("alt")
        self.window.entries["remote_precision_key2"].setText("mouseX2")
        self.window.entries["remote_rotation_x"].setText("alt")
        self.window.combo_entries["remote_rotation_x"].setText("mouseM")
        self.window.entries["remote_pull"].setText("f2")
        reset = next(
            button for button in self.window.findChildren(QToolButton, "category-reset")
            if button.accessibleName() == "Reset Remote control to defaults"
        )
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            reset.click()
        self.assertEqual(
            [self.window.entries["remote_rotation_x"].text(),
             self.window.combo_entries["remote_rotation_x"].text()],
            DEFAULTS["remote_rotation_x"].split(),
        )
        self.assertEqual(self.window.entries["remote_precision"].text(), DEFAULTS["remote_precision"])
        self.assertEqual(self.window.entries["remote_precision_key2"].text(), DEFAULTS["remote_precision_key2"])
        self.assertEqual(self.window.entries["remote_pull"].text(), DEFAULTS["remote_pull"])

    def test_remote_rotation_wheel_is_fixed(self) -> None:
        modifier = self.window.entries["remote_rotation_x"]
        wheel_x = self.window.combo_entries["remote_rotation_x"]
        wheel_y = self.window.entries["remote_rotation_y"]
        self.assertTrue(modifier.isEnabled())
        self.assertFalse(wheel_x.isEnabled())
        self.assertFalse(wheel_y.isEnabled())
        self.window._begin_edit(wheel_x)
        self.assertIsNone(self.window._active_entry)
        self.window._begin_edit(wheel_y)
        self.assertIsNone(self.window._active_entry)
        self.window._begin_edit(modifier)
        self.assertIs(self.window._active_entry, modifier)
        self.window._finish_edit()

    def test_category_reset_aligns_with_checkbox_or_description(self) -> None:
        self.window.show()
        self.window.expand_categories_button.click()
        for width, height in ((810, 900), (510, 480)):
            self.window.resize(width, height)
            self.app.processEvents()
            right_edges = []
            for title in UI_CONTEXT_SECTIONS:
                with self.subTest(width=width, category=title):
                    button = next(
                        button for button in self.window.findChildren(QToolButton, "category-reset")
                        if button.accessibleName() == f"Reset {title} to defaults"
                    )
                    rows = button.parentWidget()
                    if title == UI_SECTION_REMOTE_CONTROL:
                        notes = [
                            label for label in rows.findChildren(QLabel, "category-description")
                            if label.text().startswith("Key 1 or Key 2")
                        ]
                        self.assertEqual(len(notes), 1)
                    description = rows.findChildren(
                        QLabel, "category-description", Qt.FindChildOption.FindDirectChildrenOnly
                    )[0]
                    check = self.window.link_checks.get(title)
                    left = check if check is not None else description
                    self.assertAlmostEqual(
                        left.geometry().center().y(), button.geometry().center().y(), delta=1
                    )
                    self.assertLess(left.geometry().right(), button.geometry().left())
                    if check is not None:
                        self.assertGreater(description.y(), button.geometry().bottom())
                    right_edges.append(button.geometry().right())
            self.assertEqual(len(set(right_edges)), 1)

    def test_category_header_orders_checkbox_description_and_alternative_note(self) -> None:
        state = self.window.service.get_initial_state()
        for section in state["sections"]:
            if section["title"] == UI_SECTION_PHOTO_MODE:
                section["fields"][0]["alternative_group"] = "Example alternatives"
            elif section["title"] == UI_SECTION_REMOTE_CONTROL:
                section["description"] = "Example description"
        service = RebindService(self.directory.name)
        with patch.object(service, "get_initial_state", return_value=state):
            window = RebindWindow(service)
        try:
            window.show()
            window.expand_categories_button.click()
            self.app.processEvents()
            for title in (UI_SECTION_PHOTO_MODE, UI_SECTION_REMOTE_CONTROL):
                with self.subTest(category=title):
                    button = next(
                        button for button in window.findChildren(QToolButton, "category-reset")
                        if button.accessibleName() == f"Reset {title} to defaults"
                    )
                    rows = button.parentWidget()
                    labels = rows.findChildren(
                        QLabel, "category-description", Qt.FindChildOption.FindDirectChildrenOnly
                    )
                    note = next(label for label in labels if label.text().startswith("Key 1 or Key 2"))
                    description = next(label for label in labels if not label.text().startswith("Key 1 or Key 2"))
                    self.assertGreater(note.y(), description.geometry().bottom())
                    check = window.link_checks.get(title)
                    if check is not None:
                        self.assertAlmostEqual(
                            check.geometry().center().y(), button.geometry().center().y(), delta=1
                        )
                        self.assertGreater(description.y(), check.geometry().bottom())
                    else:
                        self.assertAlmostEqual(
                            description.geometry().center().y(), button.geometry().center().y(), delta=1
                        )
        finally:
            self.app.removeEventFilter(window)
            window.close()
            window.deleteLater()

    def test_combo_fields_fit_mouse_key_names_at_minimum_window_width(self) -> None:
        self.window.resize(510, 480)
        self.window.show()
        toggle = next(
            button for button in self.window.context_toggles
            if button.text() == UI_SECTION_REMOTE_CONTROL
        )
        toggle.setChecked(True)
        self.app.processEvents()
        for field in ("remote_rotation_x",):
            for entry in (self.window.entries[field], self.window.combo_entries[field]):
                for key in ("mouseX1", "mouseWheel"):
                    with self.subTest(field=field, key=key):
                        entry.setText(key)
                        self.assertEqual(entry.width(), self.window.entries["remote_pull"].width())
                        option = QStyleOptionFrame()
                        option.initFrom(entry)
                        content = entry.style().subElementRect(
                            QStyle.SubElement.SE_LineEditContents, option, entry
                        )
                        self.assertGreaterEqual(
                            content.width(), entry.fontMetrics().horizontalAdvance(key)
                        )
                right_edge = entry.mapTo(self.window.scroll.viewport(), QPoint(entry.width(), 0)).x()
                self.assertLessEqual(right_edge, self.window.scroll.viewport().width())

    def test_category_controls_toggle_all_sections_without_changing_bindings(self) -> None:
        self.window.show()
        self.app.processEvents()
        context = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        self.assertEqual(
            {button.accessibleName() for button in self.window.findChildren(QToolButton, "category-reset")},
            {f"Reset {title} to defaults" for title in UI_CONTEXT_SECTIONS},
        )
        context[UI_SECTION_HOUSING].setChecked(True)
        context[UI_SECTION_MINIGAMES].setChecked(True)
        self.assertEqual(list(context), list(UI_CONTEXT_SECTIONS))
        layout = self.window.bindings_layout
        self.assertLess(
            layout.indexOf(self.window.context_header), layout.indexOf(context[UI_SECTION_REMOTE_CONTROL])
        )
        bindings = self.window._binding_values()
        links = {title: check.isChecked() for title, check in self.window.link_checks.items()}
        for expanded, button in (
            (True, self.window.expand_categories_button),
            (False, self.window.collapse_categories_button),
        ):
            button.click()
            self.app.processEvents()
            for title in UI_CONTEXT_SECTIONS:
                self.assertEqual(context[title].isChecked(), expanded)
                self.assertEqual(
                    context[title].arrowType(),
                    Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow,
                )
            self.assertEqual(self.window._binding_values(), bindings)
            self.assertEqual(
                {title: check.isChecked() for title, check in self.window.link_checks.items()}, links
            )

    def test_navigation_dots_jump_to_each_section_without_expanding(self) -> None:
        self.window.show()
        for _ in range(5):
            self.app.processEvents()
        expected = [
            "Movement keys", "Menu", UI_SECTION_REMOTE_CONTROL, UI_SECTION_MINIGAMES,
            "Barber", UI_SECTION_HOUSING, "Trader", UI_SECTION_PHOTO_MODE,
        ]
        self.assertEqual([button.toolTip() for button, _target in self.window.navigation_items], expected)
        dividers = self.window.navigation.findChildren(QFrame, "section-navigation-divider")
        self.assertEqual(len(dividers), 1)
        buttons = dict((button.toolTip(), button) for button, _target in self.window.navigation_items)
        for divider, before, after in zip(
            dividers, ("Menu",), (UI_SECTION_REMOTE_CONTROL,)
        ):
            self.assertGreater(divider.y(), buttons[before].geometry().bottom())
            self.assertLess(divider.geometry().bottom(), buttons[after].y())
        navigation = self.window.navigation
        self.assertGreaterEqual(navigation.x(), self.window.scroll.geometry().right())
        first = self.window.navigation_items[0][0]
        last = self.window.navigation_items[-1][0]
        ladder_center = (
            first.mapTo(navigation.viewport(), QPoint()).y()
            + last.mapTo(navigation.viewport(), QPoint()).y() + last.height()
        ) / 2
        self.assertAlmostEqual(ladder_center, navigation.viewport().height() / 2, delta=1)
        viewport = self.window.scroll.viewport()
        for button, target in self.window.navigation_items:
            with self.subTest(section=button.toolTip()):
                self.assertEqual(button.accessibleName(), button.toolTip())
                button.click()
                self.app.processEvents()
                self.assertTrue(button.isChecked())
                self.assertGreaterEqual(target.mapTo(viewport, QPoint()).y(), 0)
                self.assertLess(target.mapTo(viewport, QPoint()).y(), viewport.height())
                if isinstance(target, QToolButton):
                    self.assertFalse(target.isChecked())

    def test_navigation_follows_main_scroll_and_scrolls_independently(self) -> None:
        self.window.resize(510, 480)
        self.window.show()
        for _ in range(5):
            self.app.processEvents()
        navigation = self.window.navigation
        main_scrollbar = self.window.scroll.verticalScrollBar()
        navigation_scrollbar = navigation.verticalScrollBar()
        main_position = main_scrollbar.value()
        navigation_scrollbar.setValue(navigation_scrollbar.maximum())
        self.assertEqual(main_scrollbar.value(), main_position)

        housing_button, housing = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_HOUSING
        )
        self.assertIsInstance(housing, QToolButton)
        housing.click()
        self.app.processEvents()
        main_scrollbar.setValue(housing.mapTo(self.window.page, QPoint()).y() + 40)
        self.assertTrue(housing_button.isChecked())
        self.assertGreaterEqual(housing_button.mapTo(navigation.viewport(), QPoint()).y(), 0)
        navigation_position = navigation.mapTo(self.window, QPoint())
        main_scrollbar.setValue(main_scrollbar.maximum())
        self.assertTrue(self.window.navigation_items[-1][0].isChecked())
        last_button = self.window.navigation_items[-1][0]
        self.assertLess(
            last_button.mapTo(navigation.viewport(), QPoint()).y(), navigation.viewport().height()
        )
        self.assertEqual(navigation.mapTo(self.window, QPoint()), navigation_position)
        minigames_button, minigames = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_MINIGAMES
        )
        self.assertIsInstance(minigames, QToolButton)
        navigation.ensureWidgetVisible(minigames_button)
        QTest.mouseClick(minigames_button, Qt.MouseButton.LeftButton)
        self.assertTrue(minigames_button.isChecked())
        self.assertTrue(housing.isChecked())
        self.assertFalse(minigames.isChecked())
        self.assertGreaterEqual(minigames.mapTo(self.window.scroll.viewport(), QPoint()).y(), 0)
        first_button, _target = self.window.navigation_items[0]
        navigation.ensureWidgetVisible(first_button)
        first_button.setFocus()
        QTest.keyClick(first_button, Qt.Key.Key_Space)
        self.assertTrue(first_button.isChecked())

    def test_navigation_hover_label_is_immediate_and_aligned_with_dot(self) -> None:
        self.window.show()
        self.app.processEvents()
        button = self.window.navigation_items[4][0]
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        QTest.mouseMove(button, button.rect().center())
        label = self.window.navigation_label
        self.assertTrue(label.isVisible())
        self.assertEqual(label.text(), button.toolTip())
        dot_center = button.mapTo(self.window, QPoint(0, button.height() // 2))
        self.assertAlmostEqual(label.y() + label.height() / 2, dot_center.y(), delta=1)
        self.assertLess(label.geometry().right(), dot_center.x())
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.assertFalse(label.isVisible())

    def test_first_category_dot_shows_category_controls(self) -> None:
        self.window.show()
        self.app.processEvents()
        self.window.expand_categories_button.click()
        self.app.processEvents()
        button, target = next(
            item for item in self.window.navigation_items if item[0].toolTip() == UI_SECTION_REMOTE_CONTROL
        )
        button.click()
        self.app.processEvents()
        viewport = self.window.scroll.viewport()
        self.assertEqual(self.window.context_header.mapTo(viewport, QPoint()).y(), 16)
        for control in (self.window.expand_categories_button, self.window.collapse_categories_button):
            self.assertGreaterEqual(control.mapTo(viewport, QPoint()).y(), 0)
            self.assertLess(control.mapTo(viewport, QPoint()).y() + control.height(), viewport.height())
        self.assertTrue(button.isChecked())
        self.assertTrue(target.isChecked())

    def test_toggling_category_keeps_header_stable_during_layout(self) -> None:
        self.window.show()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_HOUSING
        )
        for width, height in ((760, 900), (460, 480)):
            self.window.resize(width, height)
            self.app.processEvents()
            self.window.scroll.ensureWidgetVisible(toggle, 0, 100)
            self.app.processEvents()
            scrollbar = self.window.scroll.verticalScrollBar()
            original_scroll = scrollbar.value()
            original_y = toggle.mapTo(self.window.scroll.viewport(), QPoint()).y()
            for expanded in (True, False):
                with self.subTest(width=width, expanded=expanded):
                    toggle.click()
                    for _ in range(5):
                        self.app.processEvents()
                        self.assertEqual(scrollbar.value(), original_scroll)
                        self.assertEqual(toggle.mapTo(self.window.scroll.viewport(), QPoint()).y(), original_y)

    def test_minigames_toggle_keeps_previous_header_stable_immediately(self) -> None:
        self.window.show()
        buttons = {
            button.text(): button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle"
        }
        minigames = buttons[UI_SECTION_MINIGAMES]
        previous = buttons[UI_SECTION_REMOTE_CONTROL]
        viewport = self.window.scroll.viewport()
        for width, height in ((760, 900), (460, 480)):
            self.window.resize(width, height)
            for _ in range(5):
                self.app.processEvents()
            self.window.scroll.ensureWidgetVisible(minigames, 0, 100)
            self.app.processEvents()
            original = [
                (button.mapTo(viewport, QPoint()).y(), button.height())
                for button in (previous, minigames)
            ]
            original_scroll = self.window.scroll.verticalScrollBar().value()
            for expanded in (True, False):
                with self.subTest(width=width, expanded=expanded):
                    QTest.mouseClick(minigames, Qt.MouseButton.LeftButton)
                    for _ in range(6):
                        self.assertEqual(self.window.scroll.verticalScrollBar().value(), original_scroll)
                        self.assertEqual(
                            [(button.mapTo(viewport, QPoint()).y(), button.height())
                             for button in (previous, minigames)],
                            original,
                        )
                        self.app.processEvents()

    def test_clickable_bars_signal_interaction(self) -> None:
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
        )
        self.window.scroll.ensureWidgetVisible(toggle)
        self.app.processEvents()
        self.assertEqual(toggle.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        background = toggle.grab().toImage().pixelColor(toggle.width() - 5, toggle.height() // 2)
        QTest.mouseMove(toggle, QPoint(toggle.width() - 5, toggle.height() // 2))
        self.app.processEvents()
        hovered = toggle.grab().toImage().pixelColor(toggle.width() - 5, toggle.height() // 2)
        self.assertGreater(hovered.lightness(), background.lightness())
        QTest.mouseClick(toggle, Qt.MouseButton.LeftButton, pos=QPoint(toggle.width() - 5, toggle.height() // 2))
        self.assertTrue(toggle.isChecked())

        entry = self.window.entries["pinball_left"]
        row = entry.parentWidget()
        self.window.scroll.ensureWidgetVisible(row)
        self.app.processEvents()
        self.assertFalse(entry.isEnabled())
        self.assertNotEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        disabled_color = row.grab().toImage().pixelColor(5, row.height() // 2)
        QTest.mouseMove(row, QPoint(5, row.height() // 2))
        self.app.processEvents()
        self.assertEqual(row.grab().toImage().pixelColor(5, row.height() // 2), disabled_color)
        self.window.link_checks["Pinball"].setChecked(False)
        self.assertEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(self.window, QPoint(0, 0))
        self.app.processEvents()
        background = row.grab().toImage().pixelColor(5, row.height() // 2)
        QTest.mouseMove(row, QPoint(5, row.height() // 2))
        self.app.processEvents()
        hovered = row.grab().toImage().pixelColor(5, row.height() // 2)
        self.assertGreater(hovered.lightness(), background.lightness())
        label = row.findChild(QLabel, "binding-name")
        self.assertEqual(label.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        QTest.mouseMove(label)
        self.app.processEvents()
        self.assertGreater(
            row.grab().toImage().pixelColor(5, row.height() // 2).lightness(),
            background.lightness(),
        )
        QTest.mouseClick(label, Qt.MouseButton.LeftButton)
        self.assertIs(self.window._active_entry, entry)
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.IBeamCursor)
        self.window.entries["menu_left2"].setText("v")
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.IBeamCursor)
        self.window._finish_edit()
        self.assertEqual(entry.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.window.link_checks["Pinball"].setChecked(True)
        self.assertNotEqual(row.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        self.assertEqual(self.window.keys_toggle.cursor().shape(), Qt.CursorShape.PointingHandCursor)

    def test_context_and_minigame_section_order(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        titles = [section["title"] for section in sections]
        self.assertEqual(titles[:7], [
            "Movement keys", "Menu navigation", "Menu navigation 2", "Menu action keys",
            "Enter game", "Axiom Force", "Cursor",
        ])
        axiom = titles.index("Axiom Force")
        self.assertEqual(titles[axiom - 1], "Enter game")
        self.assertNotIn("Interaction", titles)
        cursor = titles.index("Cursor")
        self.assertEqual(
            titles[cursor + 1:],
            [
                UI_SECTION_REMOTE_CONTROL, UI_SECTION_MINIGAMES, "Barber",
                "Housing", "Trader", UI_SECTION_PHOTO_MODE,
            ],
        )
        self.assertCountEqual(
            [field["field"] for section in sections for field in section["fields"]
             if not field["reference_to"]],
            [spec.setting_id for spec in BINDINGS],
        )

    def test_section_order_follows_registry(self) -> None:
        reordered = tuple(spec for spec in BINDINGS if spec.ui_section == UI_SECTION_PHOTO_MODE) + tuple(
            spec for spec in BINDINGS if spec.ui_section != UI_SECTION_PHOTO_MODE
        )
        with patch("rebind_ui.ui_state.BINDINGS", reordered):
            sections = self.window.service.get_initial_state()["sections"]
        self.assertEqual(sections[0]["title"], UI_SECTION_PHOTO_MODE)

    def test_shared_references_are_read_only_and_follow_their_source(self) -> None:
        menu_label = self.window.entries["slot7"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(menu_label.text(), "Menu 7")
        details_label = self.window.entries["details_guide"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(details_label.text(), "Details / guide")
        for field, source, value in (
            ("rock_paper_start_rock", "slot2", "j"),
            ("rock_paper_paper", "slot4", "l"),
            ("rock_paper_scissors", "slot7", "5"),
            ("card_call", "minigame_start", "f9"),
        ):
            with self.subTest(field=field):
                reference = self.window.reference_entries[field]
                self.assertFalse(reference.isEnabled())
                self.window._begin_edit(reference)
                self.assertIsNone(self.window._active_entry)
                self.window.entries[source].setText(value)
                self.assertEqual(reference.text(), value)
                self.assertNotIn(field, self.window._binding_values())
        self.assertNotIn("Rock paper scissors", self.window.link_checks)
        self.assertNotIn("Card minigames", self.window.link_checks)
        self.window._reset_defaults()
        self.assertEqual(self.window.reference_entries["rock_paper_scissors"].text(), "u")
        self.assertEqual(self.window.reference_entries["card_call"].text(), "e")

    def test_minigame_labels_do_not_include_default_keys(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = [section for section in sections if section["title"] == UI_SECTION_MINIGAMES]
        fields = {field["field"]: field for section in minigames for field in section["fields"]}
        self.assertEqual(fields["card_view_hand"]["label"], "View hand")
        self.assertEqual(fields["card_half_raise"]["label"], "Half-raise")
        for field in fields.values():
            self.assertNotIn("controller", field["label"].casefold())
            self.assertNotIn("(default ", field["label"].casefold())
        self.assertEqual(fields["claw_x"]["label"], "Bet amount 2")
        self.window.entries["card_half_raise"].setText("f12")
        self.window.entries["slot5"].setText("b")
        self.assertEqual(self.window.entries["card_half_raise"].text(), "f12")
        label = self.window.entries["card_half_raise"].parentWidget().findChild(QLabel, "binding-name")
        self.assertEqual(label.text(), "Half-raise")

    def test_minigame_sections_expose_only_verified_actions(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        minigames = next(section for section in sections if section["title"] == UI_SECTION_MINIGAMES)
        groups: dict[str, list[dict[str, str]]] = {}
        for field in minigames["fields"]:
            groups.setdefault(field["group"], []).append(field)
        self.assertEqual(list(groups), list(MINIGAME_UI_SUBGROUPS))
        for fields in groups.values():
            ends = [index for index, field in enumerate(fields) if field["default"] == "escape"]
            if ends:
                self.assertEqual(ends, list(range(ends[0], len(fields))))
        self.assertEqual(
            [field["field"] for field in groups["General"]],
            ["minigame_start", "minigame_instructions", "minigame_leaderboard", "minigame_cancel"],
        )
        self.assertEqual([field["label"] for field in groups["Rock paper scissors"]], [
            "Start / Rock (Menu 2)", "Paper (Menu 4)", "Scissors (Menu 7)",
        ])
        self.assertEqual([field["label"] for field in groups["Cards"]], [
            "View hand", "Check", "All-in", "Half-raise", "Raise", "Call (shared Start / Bet)", "Fold",
        ])
        self.assertEqual([field["label"] for field in groups["Arm wrestling"]], [
            "Increase strength", "Quick-time action",
        ])
        self.assertNotIn("Minigame combinations", [section["title"] for section in sections])
        self.assertFalse(any(
            field.startswith(("minigame_key_", "minigame_combination"))
            for field in self.window.entries
        ))
        self.assertEqual([field["label"] for field in groups["Fishing"]], ["Reel"])
        self.assertEqual([field["label"] for field in groups["Milking cow"]], ["Left", "Right"])
        self.assertEqual(groups["General"][-1]["label"], "Cancel / Stop")
        self.assertNotIn("fishing_end", self.window.entries)
        self.assertNotIn("milking_end", self.window.entries)

    def test_minigame_explanations_are_simplified(self) -> None:
        row = self.window.entries["minigame_start"].parentWidget()
        container = row.parentWidget()
        layout = container.layout()
        headings = {
            label.text(): label for label in container.findChildren(QLabel, "binding-subheading")
        }
        after_general = layout.itemAt(layout.indexOf(headings["General"]) + 1).widget()
        self.assertIs(after_general, row)
        after_cards = layout.itemAt(layout.indexOf(headings["Cards"]) + 1).widget()
        self.assertIsInstance(after_cards, QLabel)
        self.assertEqual(after_cards.text(), "Keys must be unique. Call follows General Start / Bet.")
        after_arm = layout.itemAt(layout.indexOf(headings["Arm wrestling"]) + 1).widget()
        self.assertIsInstance(after_arm, QLabel)
        self.assertEqual(after_arm.text(), "Keys must be unique.")

    def test_movement_and_optional_alternative_notes_are_visible(self) -> None:
        self.window.show()
        next(
            toggle for toggle in self.window.context_toggles
            if toggle.text() == UI_SECTION_MINIGAMES
        ).setChecked(True)
        self.app.processEvents()
        minigame_rows = self.window.entries["minigame_start"].parentWidget().parentWidget()
        intro = minigame_rows.layout().itemAt(0).layout().itemAt(0).widget()
        self.assertIsInstance(intro, QLabel)
        self.assertTrue(intro.isVisible())
        self.assertIn("Editable minigame controls can use movement keys.", intro.text())
        self.assertIn("Launch must differ", intro.text())
        for field, heading in (("pinball_left", "Pinball"), ("cursor_toggle", "Cursor")):
            with self.subTest(field=field):
                row = self.window.entries[field].parentWidget()
                layout = row.parentWidget().layout()
                notes = [
                    layout.itemAt(index).widget() for index in range(layout.count())
                    if isinstance(layout.itemAt(index).widget(), QLabel)
                    and "Key 1 or Key 2 may be left blank" in layout.itemAt(index).widget().text()
                ]
                self.assertEqual(len(notes), 1)
                note = notes[0]
                preceding = layout.itemAt(layout.indexOf(note) - 1).widget()
                self.assertIsInstance(preceding, QLabel)
                self.assertIn(heading, preceding.text())
                self.assertTrue(note.isVisible())
                self.assertTrue(note.wordWrap())
                self.assertIn("Key 1 or Key 2 may be left blank", note.text())
                self.assertIn("keep at least one set", note.text())
                if field == "cursor_toggle":
                    self.assertIn("clear both combo fields", note.text())

    def test_claw_and_pinball_controls_are_grouped(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        self.assertNotIn("Gimmicks / interactive mechanics", [section["title"] for section in sections])
        self.assertFalse(any(field.startswith("gimmick_") for field in self.window.entries))
        section = next(section for section in sections if section["title"] == UI_SECTION_MINIGAMES)
        self.assertEqual(
            [(field["field"], field["label"], field["group"]) for field in section["fields"]
             if field["group"] in ("Pinball", "Pinball / Claw machine - shared", "Claw machine")],
            [
                 ("pinball_launch", "Launch", "Pinball / Claw machine - shared"),
                 ("pinball_left", "Left flipper — Key 1", "Pinball"),
                 ("pinball_left_key2", "Left flipper — Key 2", "Pinball"),
                 ("pinball_right", "Right flipper — Key 1", "Pinball"),
                 ("pinball_right_key2", "Right flipper — Key 2", "Pinball"),
                ("claw_shake", "Shake", "Claw machine"),
                ("claw_a", "Bet amount 1", "Claw machine"),
                ("claw_x", "Bet amount 2", "Claw machine"),
                ("claw_y", "Bet amount 3", "Claw machine"),
            ],
        )
        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_MINIGAMES
        )
        toggle.click()
        headings = [
            label for label in self.window.findChildren(QLabel, "binding-subheading")
            if label.isVisible()
        ]
        self.assertEqual([label.text() for label in headings], list(MINIGAME_UI_SUBGROUPS))
        check = self.window.link_checks["Pinball"]
        self.assertTrue(check.isVisible())
        self.assertEqual(
            check.parentWidget().findChildren(QCheckBox),
            [check, self.window.link_checks["Milking cow"]],
        )
        layout = check.parentWidget().layout()
        pinball_heading = next(label for label in headings if label.text() == "Pinball")
        self.assertGreater(layout.indexOf(check), layout.indexOf(pinball_heading))
        self.assertLess(layout.indexOf(check), layout.indexOf(self.window.entries["pinball_left"].parentWidget()))
        self.assertTrue(self.window.entries["pinball_launch"].isEnabled())
        self.assertTrue(self.window.entries["claw_shake"].isEnabled())
        self.assertFalse(self.window.entries["pinball_left"].isEnabled())

    def test_housing_controls_are_grouped_by_task(self) -> None:
        sections = self.window.service.get_initial_state()["sections"]
        housing = next(section for section in sections if section["title"] == UI_SECTION_HOUSING)
        fields = housing["fields"]
        self.assertEqual(
            {field["field"] for field in fields},
            {spec.setting_id for spec in BINDINGS if spec.ui_section == UI_SECTION_HOUSING},
        )
        self.assertEqual(len(fields), len({field["field"] for field in fields}))
        groups = {field["field"]: field["group"] for field in fields}
        for field in ("housing_place", "housing_cancel", "housing_mouse_close",
                      "housing_undo", "housing_redo", "housing_revert"):
            self.assertEqual(groups[field], "Confirm, cancel and history")
        for field in ("housing_delete", "housing_delete_key", "housing_rotate_left",
                      "housing_rotate_right", "housing_ctrl"):
            self.assertEqual(groups[field], "Objects and placement")
        for field in ("housing_demolition", "housing_group_demolition_modifier",
                      "housing_paint_mode"):
            self.assertEqual(groups[field], "Building and demolition")
        for previous, following in (
            ("housing_cancel", "housing_mouse_close"),
            ("housing_undo", "housing_redo"),
            ("housing_rotate_left", "housing_rotate_right"),
            ("housing_category_previous", "housing_category_next"),
            ("housing_info_previous", "housing_info_next"),
            ("housing_floor_up", "housing_floor_down"),
        ):
            order = [field["field"] for field in fields]
            self.assertEqual(order.index(following), order.index(previous) + 1)

        self.window.show()
        self.app.processEvents()
        toggle = next(
            button for button in self.window.findChildren(QToolButton)
            if button.objectName() == "category-toggle" and button.text() == UI_SECTION_HOUSING
        )
        toggle.click()
        headings = [
            label.text() for label in self.window.findChildren(QLabel)
            if label.objectName() == "binding-subheading" and label.isVisible()
        ]
        self.assertEqual(headings, [
            "Confirm, cancel and history", "Objects and placement", "Building and demolition",
            "Navigation and menus", "Camera, floors and modifiers",
        ])
        self.assertFalse(self.window.entries["housing_delete"].isEnabled())
        self.window.link_checks[UI_SECTION_HOUSING].setChecked(False)
        self.assertTrue(self.window.entries["housing_delete"].isEnabled())

    def test_real_confirmation_dialog_preserves_scroll(self) -> None:
        self.window.show()
        self.app.processEvents()
        scrollbar = self.window.scroll.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum() // 2)
        original_position = scrollbar.value()
        seen = []

        def close_dialog() -> None:
            dialog = self.app.activeModalWidget()
            seen.append((dialog, scrollbar.value()))
            if isinstance(dialog, GeneratedDialog):
                filenames = [
                    label.text() for label in dialog.findChildren(QLabel)
                    if label.objectName() == "dialog-filename"
                ]
                folder = dialog.findChild(QLabel, "dialog-folder")
                seen.append((filenames, folder.text() if folder else ""))
                dialog.accept()

        QTimer.singleShot(0, close_dialog)
        self.window._generate()
        self.app.processEvents()
        self.assertEqual(len(seen), 2)
        self.assertIsInstance(seen[0][0], GeneratedDialog)
        self.assertEqual(seen[0][1], original_position)
        self.assertEqual(seen[1][0], ["inputmap.xml", "inputmap_common.xml"])
        self.assertEqual(
            seen[1][1], str(Path(self.directory.name) / "Movement_keys_rebind/files/0012/ui")
        )
        self.assertEqual(scrollbar.value(), original_position)

    def test_generation_failure_does_not_show_success_popup(self) -> None:
        self.window.inputmap_path["input"].setText("missing.xml")
        with patch.object(GeneratedDialog, "exec") as popup:
            self.window._generate()
        popup.assert_not_called()
        self.assertEqual(self.window.status_label.property("kind"), "error")

    def test_launch_conflict_prevents_mod_generation(self) -> None:
        self.window.entries["pinball_launch"].setText("mouseR")
        with patch.object(GeneratedDialog, "exec") as popup:
            self.window._generate()
        popup.assert_not_called()
        self.assertIn("Launch", self.window.status_label.text())
        self.assertIn("Right flipper", self.window.status_label.text())
        self.assertFalse((Path(self.directory.name) / "Movement_keys_rebind").exists())

    def test_categories_without_menu_links_have_no_checkbox(self) -> None:
        self.assertNotIn("Claw machine", self.window.link_checks)
        self.assertNotIn("Fishing", self.window.link_checks)
        self.assertTrue(self.window.entries["claw_x"].isEnabled())
        self.assertTrue(self.window.entries["fishing_reel"].isEnabled())
