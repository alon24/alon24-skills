# Orca 3MF notes (for the one building the files)

## Structure

- A 3MF is a zip. `Metadata/project_settings.config` holds the printer, process and filament settings. Copy it from the person's own saved Orca project so their setup comes with it.
- `Metadata/model_settings.config` holds per-object settings (layer height, walls, supports, extruder) and the plate list. Put overrides on the object, not in the global process.
- `Metadata/layer_heights_profile.txt` stores variable layer heights.
- Give every object a unique name. Orca matches objects by name.

## Plates

- Orca assigns objects to plates by position, in a grid. Columns = Orca's `compute_colum_count` (4 plates = 2 columns, 5 = 3 columns). Spacing = bed width × 1.2. Wrong columns put every kit on the wrong plate.
- Name each plate with the filaments it uses, for example "2 Chassis [Black, Silver PETG]".
- Per-plate layer heights plus a prime tower: Orca refuses to slice. Use one layer height or no tower.

## Slicing headless

```bash
flatpak run --filesystem=<dir> io.github.Snapmaker.Snapmaker_Orca \
  --allow-newer-file --slice 1 --outputdir <dir> file.3mf
python3 scripts/check_gcode.py <dir>/plate_1.gcode
```

Only plate 1 slices reliably from the command line on generated multi-plate files. Check other plates in the app, or put the plate to check first in a copy.

## Snapmaker Orca quirks

- Per-object first layer speed seems to be ignored. Set it in the process.
- With a support top gap above 0, the first layer over support is printed as "bridge" (bridge speed and fan), not "bottom surface".
- Orca takes the bed temperature from the first filament.

- **All slots of one material get identical filament settings** (copy slot 1's per-filament keys to the others, keep only colour and cost). A slot left on a different base preset ("Generic PETG" vs the user's) silently prints differently. Tell the person not to re-pick presets in the slot boxes: that discards the file's changes; the "*" marker shows only on the slot Orca is editing (slot 1); the others still carry the changes, verified in the sliced G-code. (GT3 RS, 2026-11-27)
- **How Orca names slots from a 3MF:** "<preset>(<file>.3mf)" means the values embedded in the file (good). "-1" is added when two embedded slots differ in anything, even just filament_cost. A plain user-preset name means the slot now uses that saved preset instead of the file's values: check that preset's JSON (user/default/filament/) before printing. A preset the person saved earlier can be stale (the GT3 RS 'PETG ilan GT3 tested' lacked the later fan ramp and flow).
