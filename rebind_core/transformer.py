
import html
import re

from .patterns import (
    INPUT_BLOCK_RE,
    NAME_ATTR_RE,
)
from .rule_catalog import BINDINGS
from .types import BindingSpec, InputTarget, RebindConfig, SourceFile, TagSelector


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


def _selector_matches_tag(selector: TagSelector, tag_name: str, tag: str) -> bool:
    if selector.tag and selector.tag != tag_name:
        return False
    if selector.tags and tag_name not in selector.tags:
        return False
    if selector.names:
        name_value = _attr_value(tag, "Name")
        if name_value not in selector.names:
            return False
    if selector.attribute and _attr_value(tag, selector.attribute) is None:
        return False
    if selector.values:
        value = _attr_value(tag, selector.attribute)
        if selector.token_values:
            if value is None or not any(token in selector.values for token in value.split()):
                return False
        elif value not in selector.values:
            return False
    return True


def _target_matches_input_name(input_name: str, target: InputTarget) -> bool:
    if target.exact_input_names and input_name not in target.exact_input_names:
        return False
    return not target.input_name_substrings or any(
        substring in input_name for substring in target.input_name_substrings
    )


_BINDINGS_BY_SOURCE: dict[SourceFile, tuple[tuple[BindingSpec, InputTarget], ...]] = {
    source_file: tuple(
        (binding, target)
        for binding in BINDINGS
        for target in binding.targets
        if target.source_file == source_file and not target.ignore
    )
    for source_file in SourceFile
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
        (binding, target)
        for binding, target in _BINDINGS_BY_SOURCE[source_file]
        if _target_matches_input_name(input_name, target)
    )

    token_rules = [
        binding for binding, _target in applicable_rules if binding.source_key
    ]
    direct_rules = [
        binding for binding, _target in applicable_rules if not binding.source_key
    ]

    active_remaps: dict[str, str] = {}
    key_selectors: list[TagSelector] = []
    for rule in token_rules:
        active_remaps.setdefault(rule.source_key, config.key_values[rule.field])
        key_selectors.append(rule.selector)

    def replace_key_in_tag(tag_match: re.Match[str]) -> str:
        tag_name = tag_match.group(1)
        tag = tag_match.group(0)
        selector = next((s for s in key_selectors if _selector_matches_tag(s, tag_name, tag)), None)
        current_tag = tag
        if selector is not None:
            raw_value = _attr_value(tag, selector.attribute)
            if raw_value is not None:
                remapped_value = " ".join(active_remaps.get(tok, tok) for tok in raw_value.split())
                if remapped_value != raw_value:
                    current_tag = _set_attr_value(tag, selector.attribute, remapped_value)

        for rule in direct_rules:
            if _selector_matches_tag(rule.selector, tag_name, tag):
                value = config.key_values[rule.field]
                if rule.alternative_group and not value.strip():
                    return ""
                if rule.selector.token_values:
                    original = _attr_value(tag, rule.selector.attribute)
                    current = _attr_value(current_tag, rule.selector.attribute)
                    if original is not None and current is not None:
                        value = " ".join(
                            config.key_values[rule.field] if token in rule.selector.values else changed
                            for token, changed in zip(original.split(), current.split())
                        )
                current_tag = _set_attr_value(current_tag, rule.selector.attribute, value)
        return current_tag

    new_body = TAG_RE.sub(replace_key_in_tag, body)

    return f"<Input{attrs}>{new_body}{match.group(3)}"


def process_text(text: str, config: RebindConfig, source_file: SourceFile) -> str:
    return INPUT_BLOCK_RE.sub(
        lambda m: transform_input_block(m, config, source_file),
        text,
    )
