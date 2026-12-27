
import html
import re

from .patterns import (
    INPUT_BLOCK_RE,
    NAME_ATTR_RE,
)
from .rule_catalog import BINDINGS
from .types import RebindDefinition, RebindConfig, ReplacementMode, RuleGroup, SourceFile


TAG_RE = re.compile(r"<([A-Za-z_][A-Za-z0-9_]*)\b[^>]*?/?>")


def _attr_value(tag: str, attr: str) -> str | None:
    match = re.search(rf'\b{re.escape(attr)}="([^"]*)"', tag)
    return html.unescape(match.group(1)) if match else None


def _set_attr_value(tag: str, attr: str, value: str) -> str:
    attr_re = re.compile(rf'\b{re.escape(attr)}="[^"]*"')
    replacement = f'{attr}="{html.escape(value, quote=True)}"'

    if attr_re.search(tag):
        return attr_re.sub(lambda _: replacement, tag, count=1)
    return tag


def _device_matches(
    definition: RebindDefinition, tag_name: str, tag: str, *, original_value: str | None = None
) -> bool:
    if definition.device_types and tag_name not in definition.device_types:
        return False
    if definition.device_names:
        name_value = _attr_value(tag, "Name")
        if name_value not in definition.device_names:
            return False
    if definition.key_or_time and _attr_value(tag, definition.key_or_time) is None:
        return False
    if definition.rule_group == RuleGroup.SPECIFIC and definition.replacement_mode in (
        ReplacementMode.REPLACE_KEY,
        ReplacementMode.REPLACE_EXACT_VALUE,
    ):
        value = _attr_value(tag, definition.key_or_time)
        expected = definition.original_value if original_value is None else original_value
        if definition.replacement_mode == ReplacementMode.REPLACE_KEY:
            if value is None or expected not in value.split():
                return False
        elif value != expected:
            return False
    return True


def _matches_input_name(input_name: str, definition: RebindDefinition, source_file: SourceFile) -> bool:
    if source_file == SourceFile.INPUTMAP:
        if input_name in definition.inputmap_modifier_names:
            return True
        names, fragments = definition.inputmap_names, definition.inputmap_names_containing
        all_names = definition.all_inputmap_names
    else:
        names, fragments = definition.inputmap_common_names, definition.inputmap_common_names_containing
        all_names = definition.all_inputmap_common_names
    if all_names:
        return True
    if not (names or fragments):
        return False
    if names and input_name not in names:
        return False
    return not fragments or any(fragment in input_name for fragment in fragments)


_BINDINGS_BY_SOURCE: dict[SourceFile, tuple[RebindDefinition, ...]] = {
    SourceFile.INPUTMAP: tuple(
        binding for binding in BINDINGS
        if binding.all_inputmap_names or binding.inputmap_names or binding.inputmap_names_containing
        or binding.inputmap_modifier_names
    ),
    SourceFile.INPUTMAP_COMMON: tuple(
        binding for binding in BINDINGS
        if binding.all_inputmap_common_names or binding.inputmap_common_names or binding.inputmap_common_names_containing
    ),
}


def transform_input_block(
    match: re.Match[str],
    config: RebindConfig,
    source_file: SourceFile,
) -> str:
    attrs = match.group(1)
    body = match.group(2)

    name_match = NAME_ATTR_RE.search(attrs)
    input_name = name_match.group(1) if name_match else ""

    applicable_rules = tuple(
        binding
        for binding in _BINDINGS_BY_SOURCE[source_file]
        if _matches_input_name(input_name, binding, source_file)
    )

    general_rules = [
        binding for binding in applicable_rules
        if binding.rule_group == RuleGroup.GENERAL
    ]
    specific_rules = [
        binding for binding in applicable_rules
        if binding.rule_group == RuleGroup.SPECIFIC
    ]

    active_remaps: dict[str, str] = {}
    for rule in general_rules:
        active_remaps.setdefault(rule.original_value, config.key_values[rule.setting_id])

    def replace_key_in_tag(tag_match: re.Match[str]) -> str:
        tag_name = tag_match.group(1)
        tag = tag_match.group(0)
        device_rule = next((rule for rule in general_rules if _device_matches(rule, tag_name, tag)), None)
        current_tag = tag
        if device_rule is not None:
            raw_value = _attr_value(tag, device_rule.key_or_time)
            if raw_value is not None:
                remapped_value = " ".join(active_remaps.get(tok, tok) for tok in raw_value.split())
                if remapped_value != raw_value:
                    current_tag = _set_attr_value(tag, device_rule.key_or_time, remapped_value)

        for rule in specific_rules:
            modifier_only = source_file == SourceFile.INPUTMAP and input_name in rule.inputmap_modifier_names
            original_value = None
            if modifier_only:
                original_value = next(token for token in rule.original_value.split() if token != rule.fixed_key)
            if _device_matches(rule, tag_name, tag, original_value=original_value):
                value = config.key_values[rule.setting_id]
                if modifier_only:
                    tokens = value.split()
                    if len(tokens) != 2 or tokens[-1] != rule.fixed_key or tokens[0] == rule.fixed_key:
                        raise ValueError(f"'{rule.setting_id}' requires a modifier and '{rule.fixed_key}'.")
                    value = tokens[0]
                if rule.alternative_group and not value.strip():
                    return ""
                if rule.replacement_mode == ReplacementMode.REPLACE_KEY:
                    original = _attr_value(tag, rule.key_or_time)
                    current = _attr_value(current_tag, rule.key_or_time)
                    if original is not None and current is not None:
                        value = " ".join(
                            config.key_values[rule.setting_id] if token == rule.original_value else changed
                            for token, changed in zip(original.split(), current.split())
                        )
                current_tag = _set_attr_value(current_tag, rule.key_or_time, value)
        return current_tag

    new_body = TAG_RE.sub(replace_key_in_tag, body)

    return f"<Input{attrs}>{new_body}{match.group(3)}"


def process_text(text: str, config: RebindConfig, source_file: SourceFile) -> str:
    return INPUT_BLOCK_RE.sub(
        lambda m: transform_input_block(m, config, source_file),
        text,
    )
