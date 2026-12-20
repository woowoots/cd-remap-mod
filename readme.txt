Crimson Desert Key Rebind Tool
==============================

What this does
--------------
This tool reads the original (vanilla) inputmap.xml and inputmap_common.xml files from Crimson Desert, lets you pick new movement and menu keys through a simple GUI, and writes the modified files into the Movement_keys_rebind mod folder.

How to use
----------
1. Make sure the vanilla source files are in the "vanilla_sources_files" folder next to this executable:
      vanilla_sources_files/inputmap.xml
      vanilla_sources_files/inputmap_common.xml

2. Run the executable:
      Windows : double-click CrimsonKeyRebind.exe
      Linux   : double-click CrimsonKeyRebind or run it from a terminal

3. Fill in the keys you want to use (for example Up = w, Left = a, etc.).
      Menu navigation keys (left/right) and menu slot keys are allowed to overlap by design.
      Movement keys must be unique and separate from the other bindings.
      Barber, housing, trade and minigame categories can be expanded or collapsed.
      Use "Expand all" or "Collapse all" beside MINIGAMES to toggle only
      the       minigame sections. Barber, Trader and Housing remain independently controlled.
      The General minigames dot also brings these group controls into view.
      Hover over the centered dots on the right to see section names, and
      click a dot to jump to that section. Menu controls share one dot.
      Dividers separate general controls, barber/housing/trader, and minigames.
      The ladder stays independent of the main scroll.
      Housing controls are grouped by purpose, with related actions together.
      Claw machine and pinball share a section: Launch and Shake are common
      controls, while the three numbered claw-machine keys select bet amounts.
      Combination actions are under General minigames and have their own
      menu-link setting.
      Undo and redo each use a two-key combination. Paint fill
      mode and brush size share one binding.
      "Keep menu keys linked" is enabled by default where available: linked
      fields follow the menu keys and are disabled. Uncheck it to edit them
      independently. Movement controls continue to follow the movement keys.
      Barber includes DyeView keyboard controls; mouse and wheel controls are
      unchanged. Focused customization and rollback remain independent.
      Entered keys must be in the usable key list shown by the app.
      Use "Save layout" to save all bindings and category link settings to a
      JSON file, and "Load layout" to restore them later. Source file paths
      are not included. New bindings in a later version use their defaults
      or follow their linked menu keys. Removed settings in older
      layouts are ignored and reported when loading.

4. Click "Generate files". A confirmation pop-up appears when generation succeeds.

5. The tool will overwrite the files inside:
      Movement_keys_rebind/files/0012/ui/inputmap.xml
      Movement_keys_rebind/files/0012/ui/inputmap_common.xml

6. Import the "Movement_keys_rebind" folder into your mod manager and enable it.

Notes
-----
- w a s d become rebindable
- The vanilla source files are never modified.
- Some minigame inputs use numbered action labels because their in-game
  function is not named in the source files.
- Housing mode defaults to X in the updated source files, instead of F.
- Housing and minigame movement controls using W/A/S/D follow the movement
  bindings; mouse motion and wheel inputs retain their original behavior.
- Clicking "Generate files" again will overwrite the output files in Movement_keys_rebind.
- Movement_keys_rebind is the folder you import into the mod manager.

UI code structure
-----------------
- rebind_ui/app.py: main window, interactions, and startup.
- rebind_ui/service.py: layout persistence and file generation.
- rebind_ui/widgets.py: keyboard preview and confirmation dialog.
- rebind_ui/styles.py: application stylesheet.
