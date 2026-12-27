import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from rebind_core.patterns import INPUT_BLOCK_RE, NAME_ATTR_RE
from rebind_ui.app import RebindWindow
from rebind_ui.service import RebindService


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "vanilla_sources_files"


def input_block(text: str, name: str) -> str:
    for match in INPUT_BLOCK_RE.finditer(text):
        name_match = NAME_ATTR_RE.search(match.group(1))
        if name_match and name_match.group(1) == name:
            return match.group(2)
    raise AssertionError(f"Input {name!r} not found")


class UiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.window = RebindWindow(RebindService(self.directory.name))
        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window.inputmap_common_path["input"].setText(str(SOURCES / "inputmap_common.xml"))

    def tearDown(self) -> None:
        self.app.removeEventFilter(self.window)
        self.window.close()
        self.directory.cleanup()

    def _reopen_window(self) -> None:
        self.app.removeEventFilter(self.window)
        self.window.close()
        self.window.deleteLater()
        self.window = RebindWindow(RebindService(self.directory.name))
        self.window.inputmap_path["input"].setText(str(SOURCES / "inputmap.xml"))
        self.window.inputmap_common_path["input"].setText(str(SOURCES / "inputmap_common.xml"))
