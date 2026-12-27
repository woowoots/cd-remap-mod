import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rebind_core.parser import get_customizable_keys
from rebind_core.rule_catalog import DEFAULTS
from rebind_core.transformer import process_text
from rebind_core.types import RebindConfig, SourceFile
from rebind_core.validation import validate_values
from rebind_ui.output_files import write_output_pair
from rebind_ui.service import RebindService


ROOT = Path(__file__).resolve().parents[1]


class GenerationSafetyTests(unittest.TestCase):
    def test_special_keys_are_escaped_without_double_encoding(self) -> None:
        values = DEFAULTS.copy()
        values["up"] = '"'
        values["photo_capture"] = "\\"
        config = RebindConfig(values)
        movement = '<Input Name="MoveUp"><KeyboardMouse Key="w &quot;" /></>'
        capture = '<Input Name="PhotoModeCapture"><KeyboardMouse Key="r" /></>'

        self.assertIn(
            'Key="&quot; &quot;"',
            process_text(movement, config, SourceFile.INPUTMAP),
        )
        self.assertIn(
            'Key="\\"',
            process_text(capture, config, SourceFile.INPUTMAP_COMMON),
        )
        values["photo_capture"] = '"'
        self.assertIn(
            'Key="&quot;"',
            process_text(capture, RebindConfig(values), SourceFile.INPUTMAP_COMMON),
        )

    def test_non_finite_hold_delays_are_rejected(self) -> None:
        keys = get_customizable_keys(
            (ROOT / "vanilla_sources_files" / "inputmap.xml").read_text(encoding="utf-8")
        )
        for delay in ("nan", "inf", "-inf", "1e999"):
            with self.subTest(delay=delay):
                values = DEFAULTS.copy()
                values["axiom_force_hold_delay"] = delay
                valid, message = validate_values(values, keys)
                self.assertFalse(valid)
                self.assertIn("finite", message)

        values = DEFAULTS.copy()
        values["axiom_force_hold_delay"] = "0.2"
        self.assertTrue(validate_values(values, keys)[0])

    def test_generation_accepts_and_escapes_quote_key(self) -> None:
        values = DEFAULTS.copy()
        values["photo_capture"] = '"'
        sources = ROOT / "vanilla_sources_files"
        with tempfile.TemporaryDirectory() as directory:
            result = RebindService(directory).generate(
                values, str(sources / "inputmap.xml"), str(sources / "inputmap_common.xml")
            )
            self.assertTrue(result["ok"], result)
            common = Path(result["files"][1]).read_text(encoding="utf-8")
            capture = common.split('<Input Name="PhotoModeCapture">', 1)[1].split("</>", 1)[0]
            self.assertIn('<KeyboardMouse Key="&quot;" Method="downonce"/>', capture)
            self.assertIn('<KeyboardMouse Key="&quot;" Method="release"/>', capture)

    def test_generation_keeps_remote_wheel_without_adding_shift_or_editing_source(self) -> None:
        sources = ROOT / "vanilla_sources_files"
        source = sources / "inputmap.xml"
        original = source.read_bytes()
        values = DEFAULTS | {"remote_rotation_x": "f4 mouseWheel"}
        with tempfile.TemporaryDirectory() as directory:
            result = RebindService(directory).generate(
                values, str(source), str(sources / "inputmap_common.xml")
            )
            self.assertTrue(result["ok"], result)
            output = Path(result["files"][0]).read_text(encoding="utf-8")
            section = output.split("<AllowCustomizeInputKey>", 1)[1].split("</AllowCustomizeInputKey>", 1)[0]
            self.assertNotRegex(section, r'\bshift\b')
            rotation = output.split('<Input Name="RemoteCatch_ControlRotation_UI">', 1)[1].split("</>", 1)[0]
            self.assertIn('Key="f4 mouseWheel"', rotation)
            self.assertIn('Key="mouseWheel"', rotation)
            self.assertEqual(source.read_bytes(), original)
            invalid = RebindService(directory).generate(
                values | {"remote_rotation_y": "f4"},
                str(source), str(sources / "inputmap_common.xml")
            )
            self.assertFalse(invalid["ok"])
            self.assertIn("mouseWheel", invalid["error"])


class OutputPairTests(unittest.TestCase):
    def test_failure_while_preparing_backups_does_not_replace_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "inputmap.xml").write_text("old first", encoding="utf-8")
            (root / "inputmap_common.xml").write_text("old second", encoding="utf-8")
            with patch("rebind_ui.output_files.shutil.copy2", side_effect=OSError("backup failed")):
                with self.assertRaisesRegex(OSError, "backup failed"):
                    write_output_pair(directory, (("inputmap.xml", "new"), ("inputmap_common.xml", "new")))
            self.assertEqual((root / "inputmap.xml").read_text(), "old first")
            self.assertEqual((root / "inputmap_common.xml").read_text(), "old second")
            self.assertFalse(list(root.glob(".keyremap-*")))

    def test_write_success_and_rollback_on_second_replace_failure(self) -> None:
        for original_first in (True, False):
            with self.subTest(original_first=original_first), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                if original_first:
                    (root / "inputmap.xml").write_text("old first", encoding="utf-8")
                (root / "inputmap_common.xml").write_text("old second", encoding="utf-8")
                replace = os.replace
                calls = 0

                def fail_second(source: str, destination: str) -> None:
                    nonlocal calls
                    calls += 1
                    if calls == 2:
                        raise OSError("second replacement failed")
                    replace(source, destination)

                files = (("inputmap.xml", "new first"), ("inputmap_common.xml", "new second"))
                with patch("rebind_ui.output_files.os.replace", side_effect=fail_second):
                    with self.assertRaisesRegex(OSError, "second replacement failed"):
                        write_output_pair(directory, files)
                if original_first:
                    self.assertEqual((root / "inputmap.xml").read_text(), "old first")
                else:
                    self.assertFalse((root / "inputmap.xml").exists())
                self.assertEqual((root / "inputmap_common.xml").read_text(), "old second")
                self.assertFalse(list(root.glob(".keyremap-*")))

                write_output_pair(directory, files)
                self.assertEqual((root / "inputmap.xml").read_text(), "new first")
                self.assertEqual((root / "inputmap_common.xml").read_text(), "new second")

    def test_failed_rollback_retains_backups_and_reports_location(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "inputmap.xml").write_text("old first", encoding="utf-8")
            (root / "inputmap_common.xml").write_text("old second", encoding="utf-8")
            replace = os.replace
            calls = 0

            def fail_replacement_and_rollback(source: str, destination: str) -> None:
                nonlocal calls
                calls += 1
                if calls >= 2:
                    raise OSError("disk error")
                replace(source, destination)

            with patch("rebind_ui.output_files.os.replace", side_effect=fail_replacement_and_rollback):
                with self.assertRaisesRegex(OSError, "Rollback failed.*Recovery files retained") as error:
                    write_output_pair(directory, (("inputmap.xml", "new"), ("inputmap_common.xml", "new")))
            staging, = root.glob(".keyremap-*")
            self.assertIn(str(staging), str(error.exception))
            self.assertEqual((staging / "0.backup").read_text(), "old first")
            self.assertEqual((root / "inputmap_common.xml").read_text(), "old second")

    def test_interruption_rolls_back_first_replacement(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "inputmap.xml").write_text("old first", encoding="utf-8")
            (root / "inputmap_common.xml").write_text("old second", encoding="utf-8")
            replace = os.replace
            calls = 0

            def interrupt_second(source: str, destination: str) -> None:
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise KeyboardInterrupt
                replace(source, destination)

            with patch("rebind_ui.output_files.os.replace", side_effect=interrupt_second):
                with self.assertRaises(KeyboardInterrupt):
                    write_output_pair(directory, (("inputmap.xml", "new"), ("inputmap_common.xml", "new")))
            self.assertEqual((root / "inputmap.xml").read_text(), "old first")
            self.assertEqual((root / "inputmap_common.xml").read_text(), "old second")
