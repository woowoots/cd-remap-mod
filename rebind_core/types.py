from dataclasses import dataclass, field as dc_field
from enum import Enum


class ValidationType(str, Enum):
    SINGLE_KEY = "single_key"
    KEY_COMBO = "key_combo"
    NON_NEGATIVE_FLOAT = "non_negative_float"


class SourceFile(str, Enum):
    INPUTMAP = "inputmap"
    INPUTMAP_COMMON = "inputmap_common"


class ReplacementMode(str, Enum):
    REPLACE_KEY = "replace_key"
    REPLACE_EXACT_VALUE = "replace_exact_value"
    REPLACE_WITHOUT_MATCHING_ORIGINAL = "replace_without_matching_original"


class RuleGroup(str, Enum):
    GENERAL = "general"
    SPECIFIC = "specific"


@dataclass(frozen=True)
class RebindDefinition:
    """One configurable rebind and its XML, UI, and validation behavior.

    Input names are matched case-sensitively against the Input Name attribute.
    If both exact names and fragments are given for a file, both must match;
    its all-input flag overrides those filters. With no filters or all-input
    flag, that file is not selected.

    Args:
        {{setting_id}}: Unique identifier used for the setting and its saved value.
        
        {{inputmap_names}} : Exact Input names to select in inputmap.xml.
        
        {{inputmap_names_containing}} : Fragments of Input names to select in
            inputmap.xml; at least one fragment must match.

        {{inputmap_modifier_names}} : Inputs for the modifier key used in combo that changes
            a fixed key's behavior. i.e : mouseWheel is vertical rotation, modifier + mouseWheel is horizontal rotation.
            
        {{all_inputmap_names}} : Select every Input in inputmap.xml.
        
        -----------
        
        {{inputmap_common_names}} : Exact Input names to select in
            inputmap_common.xml.
            
        {{inputmap_common_names_containing}} : Fragments of Input names to select
            in inputmap_common.xml; at least one fragment must match.
            
        {{all_inputmap_common_names}} : Select every Input in inputmap_common.xml.
        
        -----------
        
        {{device_types}} : Device tag names to match, such as Keyboard or
            KeyboardMouse; an empty tuple accepts any tag name.
            
        {{device_names}} : Device Name attribute values to match, such as
            OverrideKey1; an empty tuple does not filter by device Name.
            
        {{key_or_time}} : Device attribute to change, normally "Key" or "Time".
        
        
        {{original_value}} : Original attribute value or key token to match.
            It can be empty when matching inputs with different values.
            
        -----------------------------------------------------------    
            
        {{replacement_mode}} : Choose how selected inputs are changed:

            {{REPLACE_KEY}}: "r" -> "f" changes Key="r" to Key="f" and
                Key="ctrl r" to Key="ctrl f".
            {{REPLACE_EXACT_VALUE}}: "r" -> "f"
                changes Key="r" to Key="f", but leaves Key="ctrl r" unchanged.
            {{REPLACE_WITHOUT_MATCHING_ORIGINAL}}: Change the whole attribute regardless
                of its original value, e.g. Time="3.5" to Time="0.7".

            Use the corresponding ReplacementMode value. Name filters select
            which inputs each mode can change. General rules use REPLACE_KEY.

        {{rule_group}} : GENERAL rules run together first, so keys can be
            swapped. SPECIFIC rules run afterward and can override them.
            For example, Menu Slot 3 can change "r" to "f2", then Photo
            Capture can change its own "r" to "f3". Use a RuleGroup value.
            
        -----------            

        {{validation}} : Choose what the user may enter: SINGLE_KEY for
            "r", KEY_COMBO for "ctrl r", or NON_NEGATIVE_FLOAT for "0.2"
            (use the corresponding ValidationType value).

        {{key_uniqueness_group}} : Settings in the same group cannot have
            the same value. For example, two "movement" settings cannot
            both be "w". "" means no group.

        {{ui_section}} : Where the setting appears, for example "Photo Mode".

        {{ui_label}} : What the user sees, for example "Capture".

        {{fixed_key}} : A key that cannot be changed. For example, Rotation X
            keeps "mouseWheel" as the second key of its combo.

        {{disjoint_from_key_groups}} : Prevent overlap with another group.
            For example, ("movement",) prevents using a movement key.

        {{linked_setting_id}} : For example, "slot3" makes Photo Mode Capture
            follow slot3 when linking is enabled. "" means independent.

        {{alternative_group}} : For example, two "Cursor visibility" keys are
            alternatives: at least one must be set. A blank one removes its
            matched device tag from the output.

        -----------   

        {{default_value}} : Starting and reset value, for example "r" for
            Capture. It must be passed by name: default_value="r".
    """

    setting_id: str
    inputmap_names: tuple[str, ...] = ()
    inputmap_names_containing: tuple[str, ...] = ()
    inputmap_modifier_names: tuple[str, ...] = ()
    all_inputmap_names: bool = False
    inputmap_common_names: tuple[str, ...] = ()
    inputmap_common_names_containing: tuple[str, ...] = ()
    all_inputmap_common_names: bool = False
    device_types: tuple[str, ...] = ()
    device_names: tuple[str, ...] = ()
    key_or_time: str = "Key"
    original_value: str = ""
    replacement_mode: ReplacementMode = ReplacementMode.REPLACE_EXACT_VALUE
    rule_group: RuleGroup = RuleGroup.SPECIFIC
    validation: ValidationType = ValidationType.SINGLE_KEY
    key_uniqueness_group: str = ""
    ui_section: str = ""
    ui_label: str = ""
    fixed_key: str = ""
    disjoint_from_key_groups: tuple[str, ...] = ()
    linked_setting_id: str = ""
    alternative_group: str = ""
    default_value: str = dc_field(default="", kw_only=True)

    def __post_init__(self) -> None:
        if not isinstance(self.replacement_mode, ReplacementMode):
            raise TypeError(f"'{self.setting_id}' replacement_mode must be a ReplacementMode.")
        if not isinstance(self.rule_group, RuleGroup):
            raise TypeError(f"'{self.setting_id}' rule_group must be a RuleGroup.")
        if self.rule_group == RuleGroup.GENERAL and self.replacement_mode != ReplacementMode.REPLACE_KEY:
            raise ValueError(f"'{self.setting_id}' general rules must use REPLACE_KEY.")
        if self.fixed_key and self.validation not in (ValidationType.SINGLE_KEY, ValidationType.KEY_COMBO):
            raise ValueError(f"'{self.setting_id}' fixed_key requires a key or key combo.")
        if self.inputmap_modifier_names:
            original_tokens = self.original_value.split()
            if (
                self.validation != ValidationType.KEY_COMBO
                or not self.fixed_key
                or len(original_tokens) != 2
                or original_tokens.count(self.fixed_key) != 1
                or self.replacement_mode != ReplacementMode.REPLACE_EXACT_VALUE
                or self.rule_group != RuleGroup.SPECIFIC
            ):
                raise ValueError(f"'{self.setting_id}' modifier inputs require a specific fixed-key combo.")
        if not isinstance(self.disjoint_from_key_groups, tuple) or any(
            not isinstance(group, str) or not group for group in self.disjoint_from_key_groups
        ):
            raise TypeError(
                f"'{self.setting_id}' disjoint_from_key_groups must be a tuple of key-uniqueness groups; "
                "use (KEY_UNIQUENESS_GROUP_MOVEMENT,) for one group."
            )


@dataclass(frozen=True)
class RebindConfig:
    key_values: dict[str, str]


__all__ = [
    "RebindDefinition",
    "RebindConfig",
    "ReplacementMode",
    "RuleGroup",
    "SourceFile",
    "ValidationType",
]
