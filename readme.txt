Crimson Desert Key Rebind Tool
==============================

Customize movement, menu, housing, barber, trader, Photo Mode, remote control
and minigame keys.
The tool creates a mod without changing your original game files.

Getting started
---------------
1. Keep the original game input files in the "vanilla_sources_files" folder
   beside the application:
     vanilla_sources_files/inputmap.xml
     vanilla_sources_files/inputmap_common.xml
   You can also select them using Browse in the application.

2. Open CrimsonKeyRebind.exe on Windows, or CrimsonKeyRebind on Linux.

3. Click a key field and type your preferred key. Expand categories to see
   their controls. Open "Usable keys" to check accepted key names.

4. Click "Generate mod files" and wait for the success confirmation.

5. Import the "Movement_keys_rebind" folder into your mod manager and enable it.
   After changing your keys, generate again and update the mod in your manager.

Editing your keys
-----------------
- "Expand all" and "Collapse all" above the first category apply to all categories.
  Use the side navigation dots to jump between sections.
- Photo Mode exposes UI visibility, options and capture keys. Hide UI follows
  Menu 5 and Capture follows Menu 3 by default. Uncheck "Keep menu keys linked"
  in Photo Mode to edit them independently. Camera movement follows Movement
  keys. Precision movement is read-only because it appears hardcoded to Shift.
- Older layouts have Photo Mode precision reset to Shift and their removed FOV
  and previous / next option settings ignored.
- Remote control precision has two alternative keys, Ctrl and mouseX1 by
  default. The game places precision in the Aim / Guard customization group,
  so an in-game Aim / Guard rebind may also affect it.
- Remote rotation always uses the mouse wheel. Rotation X lets you change its
  modifier; Rotation Y is fixed. Older layouts with different rotation keys
  are reset to defaults when loaded.
- "shift" remains selectable, but is not added to the generated customizable-key
  list because that can prevent the game from loading its input maps.
- Minigames are grouped in one section with game-specific subheadings.
- Cards (including Call / Start), Arm wrestling, Milking cow and Photo Mode
  keys must be unique within their respective groups. This also applies when
  their keys follow linked menu controls.
- Movement keys must be unique and separate from other bindings, except
  editable minigame actions, which may share movement keys.
- Uncheck "Keep menu keys linked" to edit linked controls independently.
- Key 1 / Key 2 rows are alternatives. Either may be blank, but at least one
  must remain set. For Cursor Key 1, clear both combo fields to disable it.
- Read-only controls either follow the named setting or show a fixed key.
- Each expanded category has "Reset category to defaults". It preserves menu
  links: linked keys keep following their menu settings.
- "Save layout" and "Load layout" let you keep and restore your settings.
  Layouts from the previous minigame menu, or saved before the Menu 7
  identifier change, must be recreated.
- "Reset defaults" restores the application's default bindings.

Remembering your layout
----------------------
- Enable "Remember my layout between sessions" to restore your last session
  at startup and save changes automatically. Find it on the right, below
  Save/Load. This is off by default.
- Clicking another row or leaving a field finishes the edit; Enter also
  finishes it, while Escape cancels it. Automatic saving waits until no field
  is being edited, then saves after a short delay. Closing commits the active
  edit and saves any pending changes.
- Automatic saving uses a separate snapshot, never overwriting named presets.
  Keep using "Save layout" and "Load layout" to manage your presets.
- Unfinished settings and optional blank keys are remembered too. Mod files
  are generated only when you click "Generate mod files".
- Disabling the option stops remembering changes without deleting saved files.
- Settings and the automatic snapshot are stored in the "settings" folder
  beside the executable. Layout dialogs start beside the executable by default.
  Existing settings in older locations are not moved.
- If restoration fails, the snapshot is preserved and automatic saving pauses.
  Snapshots saved before the Menu 7 identifier change cannot be restored.
  Load a layout or reset defaults to resume. Save failures are shown explicitly.
- If saving fails while closing, choose Cancel to keep editing or Discard to
  close without saving the latest changes.

Shared minigame controls
-----------------------
- Minigames > General: Start / Bet is shared by pinball, cards and arm wrestling.
  It also performs Call in cards.
- Instructions / card combinations is shared by claw, pinball and cards.
- General > Cancel / Stop controls fishing and milking. Other minigame cancel
  inputs have not been verified.
- Pinball and claw share Launch; Shake applies only to claw.
- Launch must use a different key from the other pinball and claw controls.
- Pinball flippers have Key 1 / Key 2 rows for their existing keyboard and
  mouse alternatives. Both can be changed to any usable key or mouse button.
- Rock paper scissors: Start / Rock follows Menu 2, Paper follows Menu 4,
  and Scissors follows Menu 7 in Menu action keys. Menu 7 remaps other
  originally U-bound UI actions; separate housing and barber settings override it.
- Menu action keys > Details / guide separately changes equipment status details,
  skill details, the ship crew list and the management guide. These mappings
  have not all been verified in game.

Important
---------
- Generating again overwrites the mod files, not your original source files.
- If replacing an output file fails, the tool attempts to restore the previous
  files. If restoration fails, the error shows where recovery copies were kept.
  An interrupted process or power loss can still leave the output pair mismatched.
- Housing mode defaults to X rather than F.