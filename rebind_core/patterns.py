
import re

INPUT_BLOCK_RE = re.compile(r"<Input\b([^>]*?)(?<!/)>(.*?)(<(?:/Input|/)>)", re.DOTALL)

ALLOW_CUSTOMIZE_SECTION_RE = re.compile(
    r'(<AllowCustomizeInputKey>)(.*?)(</AllowCustomizeInputKey>)',
    re.DOTALL,
)

NAME_ATTR_RE = re.compile(r'Name="([^"]*)"')

KEY_ATTR_RE = re.compile(r'Key="([^"]*)"')

TIME_ATTR_RE = re.compile(r'\bTime="[^"]*"')

KEYBOARD_MOUSE_KEY_RE = re.compile(r'(<KeyboardMouse\b[^>]*\bKey=")([^"]*)(")')

KEYBOARD_MOUSE_TAG_RE = re.compile(r"<KeyboardMouse\b[^>]*?/?>")

ROLL_EVADE_OVERRIDE_KEY_RE = re.compile(
    r'(<KeyboardMouse\b(?=[^>]*\bName="(OverrideKey1|OverrideKey2)")(?=[^>]*\bKey=")[^>]*\bKey=")([^"]*)(")'
)


__all__ = [
    "ALLOW_CUSTOMIZE_SECTION_RE",
    "INPUT_BLOCK_RE",
    "KEY_ATTR_RE",
    "KEYBOARD_MOUSE_KEY_RE",
    "KEYBOARD_MOUSE_TAG_RE",
    "NAME_ATTR_RE",
    "ROLL_EVADE_OVERRIDE_KEY_RE",
    "TIME_ATTR_RE",
]
