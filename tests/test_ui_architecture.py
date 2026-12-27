import os
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QToolButton, QVBoxLayout, QWidget

from rebind_ui.sections import SectionBuilderContext, append_section
from rebind_ui.service import RebindService, UI_SECTION_MINIGAMES


class SectionBuilderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_context_section_uses_explicit_dependencies(self) -> None:
        service = RebindService(str(Path(__file__).resolve().parents[1]))
        section = next(
            item for item in service.get_initial_state()["sections"]
            if item["title"] == UI_SECTION_MINIGAMES
        )
        parent = QWidget()
        layout = QVBoxLayout(parent)
        entries = {}
        references = {}
        combos = {}
        toggles = []
        navigation = []
        links = []
        expanded = []
        resets = []
        context = SectionBuilderContext(
            layout=layout, entries=entries, reference_entries=references,
            combo_entries=combos, context_toggles=toggles,
            add_navigation_item=lambda title, target: navigation.append((title, target)),
            add_link_check=lambda target, title: links.append((target, title)),
            section_toggled=expanded.append,
            reset_category=lambda title, fields: resets.append((title, fields)),
        )

        append_section(context, section)

        self.assertEqual(navigation, [(UI_SECTION_MINIGAMES, toggles[0])])
        self.assertTrue(any(title == "Pinball" for _, title in links))
        self.assertIn("card_raise", entries)
        self.assertFalse(references["rock_paper_scissors"].isEnabled())
        toggles[0].setChecked(True)
        self.assertEqual(expanded, [True])
        reset = parent.findChild(QToolButton, "category-reset")
        self.assertIsNotNone(reset)
        reset.click()
        self.assertEqual(resets[0][0], UI_SECTION_MINIGAMES)
        self.assertIn("card_raise", resets[0][1])
        self.assertNotIn("rock_paper_scissors", resets[0][1])
        parent.close()


if __name__ == "__main__":
    unittest.main()
