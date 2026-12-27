
import html
import re

from .rule_catalog import ALLOW_CUSTOMIZE_DEFAULTS
from .patterns import ALLOW_CUSTOMIZE_SECTION_RE, KEYBOARD_MOUSE_KEY_RE

_PRIMARY_CUSTOMIZE_ROW_TOKENS = ("q", "e", "[", "]")


class MissingCustomizeSectionError(ValueError):
    pass


def normalize_user_key(value: str) -> str:
    token = value.strip()
    if len(token) == 1:
        return token.lower()
    return token


def _normalize_key_token(token: str) -> str:
    return normalize_user_key(html.unescape(token))


def _extract_customizable_rows(text: str) -> tuple[list[list[str]], set[str]]:
    section_match = ALLOW_CUSTOMIZE_SECTION_RE.search(text)
    if not section_match:
        return [], set()

    body = section_match.group(2)
    rows: list[list[str]] = []
    seen: set[str] = set()

    for key_match in KEYBOARD_MOUSE_KEY_RE.finditer(body):
        raw_value = key_match.group(2)
        row_tokens: list[str] = []
        for tok in raw_value.split():
            normalized = _normalize_key_token(tok)
            if normalized:
                row_tokens.append(normalized)
                seen.add(normalized)
        if row_tokens:
            rows.append(row_tokens)

    return rows, seen


def get_customizable_keys(text: str) -> list[str]:
    rows, seen = _extract_customizable_rows(text)
    if not rows:
        return sorted(set(ALLOW_CUSTOMIZE_DEFAULTS))

    ordered: list[str] = []
    ordered_seen: set[str] = set()

    for row_tokens in rows:
        for tok in row_tokens:
            if tok not in ordered_seen:
                ordered_seen.add(tok)
                ordered.append(tok)

    for tok in ALLOW_CUSTOMIZE_DEFAULTS:
        normalized = _normalize_key_token(tok)
        if normalized not in ordered_seen:
            ordered_seen.add(normalized)
            ordered.append(normalized)

    return ordered


def get_customizable_key_rows(text: str) -> list[str]:
    rows, seen = _extract_customizable_rows(text)
    if not rows:
        return [" ".join(ALLOW_CUSTOMIZE_DEFAULTS)]

    formatted_rows = [" ".join(row_tokens) for row_tokens in rows]

    missing_defaults = [tok for tok in ALLOW_CUSTOMIZE_DEFAULTS if tok not in seen]
    if missing_defaults:
        formatted_rows.append(" ".join(missing_defaults))

    return formatted_rows


def _is_primary_customize_key_entry(tokens: list[str]) -> bool:
    return all(token in tokens for token in _PRIMARY_CUSTOMIZE_ROW_TOKENS)


def extract_available_keys_from_file(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as opened_file:
        return get_customizable_keys(opened_file.read())


def _prepend_unique_defaults(value: str, defaults: tuple[str, ...]) -> str:
    merged = list(defaults)
    for tok in value.split():
        if tok not in merged:
            merged.append(tok)
    return " ".join(merged)


def patch_allow_customize(text: str) -> str:

    def replace_section(section_match: re.Match[str]) -> str:
        start_tag, body, end_tag = section_match.group(1), section_match.group(2), section_match.group(3)
        rows = list(KEYBOARD_MOUSE_KEY_RE.finditer(body))
        shift_present = any("shift" in match.group(2).split() for match in rows)
        has_primary_row = any(_is_primary_customize_key_entry(match.group(2).split()) for match in rows)
        defaults = tuple(
            key for key in ALLOW_CUSTOMIZE_DEFAULTS if key != "shift" or not shift_present
        )
        rebuilt: list[str] = []
        last_end = 0
        replaced = False
        shift_added = shift_present

        for key_match in rows:
            rebuilt.append(body[last_end:key_match.start()])
            prefix, key_value, suffix = key_match.group(1), key_match.group(2), key_match.group(3)
            tokens = key_value.split()

            if not replaced and _is_primary_customize_key_entry(tokens):
                key_value = _prepend_unique_defaults(key_value, defaults)
                replaced = True
                shift_added = True
            elif not has_primary_row and not shift_added:
                key_value = _prepend_unique_defaults(key_value, ("shift",))
                shift_added = True

            rebuilt.append(f"{prefix}{key_value}{suffix}")
            last_end = key_match.end()

        rebuilt.append(body[last_end:])
        if not shift_added:
            rebuilt.append('\n\t<KeyboardMouse Key="shift"/>\n')
        return f"{start_tag}{''.join(rebuilt)}{end_tag}"

    patched_text, count = ALLOW_CUSTOMIZE_SECTION_RE.subn(replace_section, text, count=1)
    if not count:
        raise MissingCustomizeSectionError("inputmap.xml is missing the AllowCustomizeInputKey section.")
    return patched_text
