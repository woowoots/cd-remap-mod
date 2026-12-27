"""Section names and presentation metadata shared by the catalog and UI."""

UI_SECTION_MOVEMENT_KEYS = "Movement keys"
UI_SECTION_MENU_NAVIGATION = "Menu navigation"
UI_SECTION_MENU_NAVIGATION_2 = "Menu navigation 2"
UI_SECTION_MENU_ACTION_KEYS = "Menu action keys"
UI_SECTION_AXIOM_FORCE = "Axiom Force"
UI_SECTION_ENTER_GAME = "Enter game"
UI_SECTION_CURSOR = "Cursor"
UI_SECTION_HOUSING = "Housing"
UI_SECTION_TRADE = "Trader"
UI_SECTION_BARBER = "Barber"
UI_SECTION_PHOTO_MODE = "Photo Mode"
UI_SECTION_REMOTE_CONTROL = "Remote control"
UI_SECTION_GENERAL_MINIGAMES = "General minigames"
UI_SECTION_ROCK_PAPER_SCISSORS = "Rock paper scissors"
UI_SECTION_MILKING_COW = "Milking cow"
UI_SECTION_PINBALL = "Pinball"
UI_SECTION_CARD_MINIGAMES = "Card minigames"
UI_SECTION_CLAW_MACHINE = "Claw machine"
UI_SECTION_ARM_WRESTLING = "Arm wrestling"
UI_SECTION_FISHING = "Fishing"
UI_SECTION_MINIGAMES = "Minigames"

HOUSING_UI_SUBGROUPS = {
    "Confirm, cancel and history": (
        "housing_place", "housing_cancel", "housing_mouse_close",
        "housing_undo", "housing_redo", "housing_revert",
    ),
    "Objects and placement": (
        "housing_placement_type", "housing_rotate_left", "housing_rotate_right",
        "housing_ctrl", "housing_register", "housing_delete", "housing_delete_key",
    ),
    "Building and demolition": (
        "housing_wall", "housing_roof", "housing_room_ceiling",
        "housing_paint_mode",
        "housing_demolition", "housing_group_demolition_modifier",
    ),
    "Navigation and menus": (
        "housing_menu", "housing_mode_change", "housing_change_house",
        "housing_up", "housing_down", "housing_category_previous", "housing_category_next",
        "housing_order", "housing_hide_filtered", "housing_info_previous", "housing_info_next",
    ),
    "Camera, floors and modifiers": (
        "housing_floor_up", "housing_floor_down", "housing_ceiling",
        "housing_camera_modifier", "housing_shift",
    ),
}

MINIGAME_UI_SUBGROUPS = {
    "General": (
        "minigame_start", "minigame_instructions", "minigame_leaderboard", "minigame_cancel",
    ),
    "Cards": (
        "card_view_hand", "card_check", "card_all_in", "card_half_raise",
        "card_raise", "card_call", "card_fold",
    ),
    "Pinball / Claw machine - shared": ("pinball_launch",),
    "Pinball": ("pinball_left", "pinball_left_key2", "pinball_right", "pinball_right_key2"),
    "Claw machine": ("claw_shake", "claw_a", "claw_x", "claw_y"),
    "Arm wrestling": ("arm_wrestling_strength", "arm_wrestling_qte"),
    "Rock paper scissors": ("rock_paper_start_rock", "rock_paper_paper", "rock_paper_scissors"),
    "Fishing": ("fishing_reel",),
    "Milking cow": ("milking_left", "milking_right"),
}
UI_BINDING_REFERENCES = {
    UI_SECTION_ROCK_PAPER_SCISSORS: (
        ("rock_paper_start_rock", "Start / Rock (Menu 2)", "slot2"),
        ("rock_paper_paper", "Paper (Menu 4)", "slot4"),
        ("rock_paper_scissors", "Scissors (Menu 7)", "slot7"),
    ),
    UI_SECTION_CARD_MINIGAMES: (
        ("card_call", "Call (shared Start / Bet)", "minigame_start"),
    ),
}

UI_SECTION_DESCRIPTIONS = {
    UI_SECTION_MOVEMENT_KEYS: "Keep these four keys unique and separate from other groups, except editable minigame actions.",
    UI_SECTION_MENU_NAVIGATION: "Left and right must be different. These may overlap menu actions.",
    UI_SECTION_MENU_NAVIGATION_2: "Keep these unique and separate from the other key groups.",
    UI_SECTION_MENU_ACTION_KEYS: "Menus 1-7 must be unique. Menu 7 remaps other U-bound UI actions.",
    UI_SECTION_AXIOM_FORCE: "Set the hold duration in seconds. Use 0 to disable the hold.",
    UI_SECTION_ENTER_GAME: "Keyboard key used to continue from title and start-game prompts.",
    UI_SECTION_CURSOR: "Key 1 is a simultaneous combo; Key 2 is an alternative single key. Leave either alternative blank to use only the other. Generic 'shift' is supported for the combo.",
    UI_SECTION_HOUSING: "Housing actions and controls.",
    UI_SECTION_TRADE: "Transfer items and choose the transfer modifier. Generic 'shift' is supported.",
    UI_SECTION_BARBER: "Barber and DyeView keyboard controls. Mouse and wheel controls remain unchanged.",
    UI_SECTION_PHOTO_MODE: "Keys must be unique and separate from Movement keys. Precision movement appears hardcoded to Shift. Camera movement follows Movement keys; camera rotation, selection, and mouse close remain unchanged.",
    UI_SECTION_CARD_MINIGAMES: "Keys must be unique. Call follows General Start / Bet.",
    UI_SECTION_ARM_WRESTLING: "Keys must be unique.",
    UI_SECTION_MILKING_COW: "Keys must be unique.",
    UI_SECTION_ROCK_PAPER_SCISSORS: "Read-only shared controls. Change Menu 2, Menu 4 or Menu 7 in Menu action keys.",
    UI_SECTION_MINIGAMES: "Editable minigame controls can use movement keys. Pinball / Claw Launch must differ from their other controls.",
}

UI_MINIGAME_SECTIONS = (
    UI_SECTION_GENERAL_MINIGAMES,
    UI_SECTION_CARD_MINIGAMES,
    UI_SECTION_PINBALL,
    UI_SECTION_CLAW_MACHINE,
    UI_SECTION_ARM_WRESTLING,
    UI_SECTION_ROCK_PAPER_SCISSORS,
    UI_SECTION_FISHING,
    UI_SECTION_MILKING_COW,
)

UI_CONTEXT_SECTIONS = (
    UI_SECTION_REMOTE_CONTROL,
    UI_SECTION_MINIGAMES,
    UI_SECTION_BARBER,
    UI_SECTION_HOUSING,
    UI_SECTION_TRADE,
    UI_SECTION_PHOTO_MODE,
)
