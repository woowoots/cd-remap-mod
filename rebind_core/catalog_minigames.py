"""Minigame bindings."""

from ._catalog_common import (
    BindingSpec,
    KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_CLAW_MACHINE,
    UI_SECTION_FISHING,
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_MILKING_COW,
    UI_SECTION_PINBALL,
    _input_action_binding,
    input_map_common_exact_names,
    input_map_exact_names,
)


MINIGAME_BINDINGS: tuple[BindingSpec, ...] = (
    _input_action_binding(
        field="minigame_start", default_value="e",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Start / Bet", linked_to="",
        targets=(input_map_common_exact_names(
            "MiniGameInput_APress", "MiniGameInput_ARelease",
            "CardMiniGameButtonA", "CardMiniGameButtonAPress", "CardMiniGameButtonA2",
        ),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_instructions", default_value="z",
        ui_section=UI_SECTION_GENERAL_MINIGAMES,
        ui_label="Instructions / card combinations", linked_to="",
        targets=(input_map_common_exact_names("CardCombinationPress2"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_leaderboard", default_value="x",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Leaderboard / scores", linked_to="",
        targets=(input_map_common_exact_names("MiniGameOpenLeaderboard"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="minigame_cancel", default_value="escape",
        ui_section=UI_SECTION_GENERAL_MINIGAMES, ui_label="Cancel / Stop", linked_to="",
        targets=(input_map_common_exact_names("FishingEndButton", "MilkingCowEndButton"),),
        allow_movement_keys=True,
    ),

    # Milking cow
    _input_action_binding(
        field="milking_left", default_value="z",
        ui_section=UI_SECTION_MILKING_COW, ui_label="Left", linked_to="menu_left2",
        targets=(input_map_common_exact_names("MilkingCowLTDownOnce", "MilkingCowLTRelease"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="milking_right", default_value="c",
        ui_section=UI_SECTION_MILKING_COW, ui_label="Right", linked_to="menu_right2",
        targets=(input_map_common_exact_names("MilkingCowRTDownOnce", "MilkingCowRTRelease"),),
        allow_movement_keys=True,
    ),

    # Pinball
    _input_action_binding(
        field="pinball_left", default_value="z",
        ui_section=UI_SECTION_PINBALL, ui_label="Left flipper — Key 1", linked_to="menu_left2",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballLeftDownOnce", "GimmickInput_PinballLeftRelease"),
        ),
        allow_movement_keys=True,
        alternative_group="Left flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_left_key2", default_value="mouseL",
        ui_section=UI_SECTION_PINBALL, ui_label="Left flipper — Key 2", linked_to="",
        targets=(input_map_common_exact_names(
            "GimmickInput_PinballLeftDownOnce", "GimmickInput_PinballLeftRelease",
        ),),
        allow_movement_keys=True,
        alternative_group="Left flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_right", default_value="/",
        ui_section=UI_SECTION_PINBALL, ui_label="Right flipper — Key 1", linked_to="",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballRightDownOnce", "GimmickInput_PinballRightRelease"),
        ),
        allow_movement_keys=True,
        alternative_group="Right flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_right_key2", default_value="mouseR",
        ui_section=UI_SECTION_PINBALL, ui_label="Right flipper — Key 2", linked_to="",
        targets=(input_map_common_exact_names(
            "GimmickInput_PinballRightDownOnce", "GimmickInput_PinballRightRelease",
        ),),
        allow_movement_keys=True,
        alternative_group="Right flipper",
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="pinball_launch", default_value="space",
        ui_section=UI_SECTION_PINBALL, ui_label="Launch", linked_to="",
        targets=(
            input_map_common_exact_names("GimmickInput_PinballLauchDownOnce", "GimmickInput_PinballLauchRelease"),
        ),
        allow_movement_keys=True,
        key_uniqueness_group=KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,
    ),
    _input_action_binding(
        field="claw_shake", default_value="x",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Shake", linked_to="",
        targets=(input_map_common_exact_names("GimmickInput_PinballShakeDownOnce"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),

    # Card minigames
    _input_action_binding(
        field="card_view_hand", default_value="q",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="View hand", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGamePressLB"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_check", default_value="w",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Check", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonRB"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_all_in", default_value="d",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="All-in", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonRT"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_half_raise", default_value="t",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Half-raise", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonX", "CardMiniGamePressLSRS"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_raise", default_value="space",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Raise", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonY", "CardMiniGameButtonYPress"),),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="card_fold", default_value="escape",
        ui_section=UI_SECTION_CARD_MINIGAMES, ui_label="Fold", linked_to="",
        targets=(input_map_common_exact_names("CardMiniGameButtonB", "CardMiniGameButtonB2"),),
        allow_movement_keys=True,
    ),

    # Claw machine
    _input_action_binding(
        field="claw_a", default_value="1",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 1", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonA"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="claw_x", default_value="2",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 2", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonX"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),
    _input_action_binding(
        field="claw_y", default_value="3",
        ui_section=UI_SECTION_CLAW_MACHINE, ui_label="Bet amount 3", linked_to="",
        targets=(input_map_common_exact_names("ClawMachineMiniGameButtonY"),),
        allow_movement_keys=True,
        disjoint_from_key_groups=(KEY_UNIQUENESS_GROUP_PINBALL_CLAW_LAUNCH,),
    ),

    # Arm wrestling
    _input_action_binding(
        field="arm_wrestling_strength", default_value="e",
        ui_section=UI_SECTION_ARM_WRESTLING, ui_label="Increase strength", linked_to="",
        targets=(
            input_map_exact_names("Key_MiniGame_X", "Key_MiniGame_Press_X", "Key_MiniGame_Release_X"),
            input_map_common_exact_names("ArmWrestlingIncreaseStrength"),
        ),
        allow_movement_keys=True,
    ),
    _input_action_binding(
        field="arm_wrestling_qte", default_value="r",
        ui_section=UI_SECTION_ARM_WRESTLING, ui_label="Quick-time action", linked_to="",
        targets=(input_map_common_exact_names("ArmWrestling_QTEPadADown"),),
        allow_movement_keys=True,
    ),

    # Fishing
    _input_action_binding(
        field="fishing_reel", default_value="space",
        ui_section=UI_SECTION_FISHING, ui_label="Reel", linked_to="",
        targets=(input_map_common_exact_names("FishingReelPress"),),
        allow_movement_keys=True,
    ),
)
