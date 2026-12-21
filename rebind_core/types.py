from dataclasses import dataclass, field as dc_field
from enum import Enum


class ValidationType(str, Enum):
    ALLOWED_KEY = "allowed_key"
    KEY_COMBO = "key_combo"
    NON_NEGATIVE_FLOAT = "non_negative_float"


class SourceFile(str, Enum):
    INPUTMAP = "inputmap"
    INPUTMAP_COMMON = "inputmap_common"


@dataclass(frozen=True)
class InputTarget:
    """Select input blocks by source file and input-name match."""

    source_file: SourceFile
    input_name_substrings: tuple[str, ...] = ()
    # Kept for legacy callers; current bindings omit sources they do not target.
    ignore: bool = False
    exact_input_names: tuple[str, ...] = ()


@dataclass(frozen=True)
class TagSelector:
    """Select nested XML tags by tag name and attribute values."""

    tag: str = ""
    tags: tuple[str, ...] = ()
    names: tuple[str, ...] = ()
    attribute: str = "Key"
    values: tuple[str, ...] = ()
    token_values: bool = False


@dataclass(frozen=True)
class BindingSpec:
    """One configurable binding and its XML, UI, and validation behavior."""

    field: str
    source_key: str = ""
    targets: tuple[InputTarget, ...] = ()
    selector: TagSelector = dc_field(default_factory=TagSelector)
    validation: ValidationType = ValidationType.ALLOWED_KEY
    key_uniqueness_group: str = ""
    is_primary_customize_key_source: bool = False
    ui_section: str = ""
    ui_label: str = ""
    ui_width: int = 8
    ui_entry_sticky: str = ""
    extra_allowed_keys: tuple[str, ...] = ()
    disjoint_from_key_groups: tuple[str, ...] = ()
    linked_to: str = ""
    alternative_group: str = ""
    default_value: str = dc_field(default="", kw_only=True)

    def __post_init__(self) -> None:
        if not isinstance(self.disjoint_from_key_groups, tuple) or any(
            not isinstance(group, str) or not group for group in self.disjoint_from_key_groups
        ):
            raise TypeError(
                f"'{self.field}' disjoint_from_key_groups must be a tuple of key-uniqueness groups; "
                "use (KEY_UNIQUENESS_GROUP_MOVEMENT,) for one group."
            )


# Compatibility names for callers that imported the earlier generic types.
RuleTarget = InputTarget
RuleSelector = TagSelector
RuleSpec = BindingSpec


@dataclass(frozen=True)
class RebindConfig:
    key_values: dict[str, str]


__all__ = [
    "BindingSpec",
    "InputTarget",
    "TagSelector",
    "RebindConfig",
    "RuleSelector",
    "RuleSpec",
    "RuleTarget",
    "SourceFile",
    "ValidationType",
]
