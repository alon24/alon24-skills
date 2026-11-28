---
name: printable-model-kits
description: Design and check 3D-printable model kits for Orca Slicer (multi-plate 3MF, PETG and TPU parts, PLA support, small test prints). Use when making or fixing a printable kit or 3MF, choosing support or adhesion settings, or working out why a print failed.
---

# Printable model kits

Lessons from the 1:24 Civic Type R and Porsche 911 GT3 RS kits (Snapmaker U1, Orca Slicer, Nov 2026).
Most of the failed test prints could have been caught in the slicer first.

**Golden rule: no file goes to the printer until it passes the guards and the [pre-print checklist](references/preprint-checklist.md).**

## Guards (run them every time)

```bash
python3 scripts/check_fit.py --part body_*.stl --insert insert_core.stl --crush insert_ribs.stl --dir 0,0,1 --key-check   # every insert, assembled position, EVERY region it touches
python3 scripts/check_3mf.py  kit.3mf          # before slicing
python3 scripts/check_gcode.py plate_1.gcode   # after slicing (add --no-support NAME for parts that must have none)
```

Each prints PASS, CHECK (look and decide) or FAIL (fix it first). Any FAIL means don't print.
Then go through the checklist for what a script can't see (preview, model).

## Triple-check every fit before anything is printed

Fit problems are geometry: they are always visible in the model, so they must never reach the printer.
For every part that goes into another part, check **three times, three ways**:
1. **The script:** `check_fit.py` on the assembled STLs: seated overlap 0, side gap at least 0.2 mm (PETG), the insertion path clear for the insert's whole length, turned 180° it must not fit, and every crush rib bites (0.05 to 0.2 mm). Pass **every** body region the hole touches (a multi-colour body is several STLs: the fender hole bordered the black hood region, and checking only the red body said 3 ribs missed).
2. **The test piece too:** run the same checks against every test piece (its walls, rings and supports are new geometry that can block the insert). The test generator must assert overlap 0 and a clear path.
3. **By eye, with the person's hands in mind:** from which side does it go in, can a finger or tweezers reach there in the full model, and is the right way round obvious (keyed corner)? Draw it for them before they print.

## How to work

1. **Start from the person's setup.** Their printer, plate, saved Orca project and the filaments they actually own. Never use a colour or material they don't have.
2. **Model in code**, with every size as a named parameter, so a test result changes one number.
3. **Build one Orca 3MF with several plates**, copied from their saved project, so it opens with their printer and filament settings. See [orca-3mf.md](references/orca-3mf.md).
4. **Test small first.** Cut a small TEST piece from the real part (same shape, same settings) and print that before the big part.
5. **Run the guards and the checklist.** Fix every FAIL.
6. **After a print, change one thing at a time**, compared with the last file that printed well.
7. **Look at what was really printed.** Orca keeps the last sliced G-code of an open project in its temp folder (flatpak: /run/user/<uid>/.flatpak/<app>/tmp/<app>_model/<day>/<time>/Metadata/.N.gcode). Run check_gcode on THAT after a failure, not on your own slice.
8. **Keep a per-part print guide current.** Every kit has a `PRINT_GUIDE.md` written by a script from the real 3MF files (slots, temperatures, fan, each plate's overrides, support blockers) plus hand-kept notes per part (orientation, fit, what to watch). Regenerate it on every build; update the notes whenever a part or a print result changes. Writing it is also a check: it showed the kit still had the profile's 15–40 % PETG fan after the tests had moved to 40–70 %.
9. **Never overwrite or delete.** A rebuild must copy a file the person saved from Orca to archive/ before writing over it. Don't overwrite a file the person saved in Orca. Move old files into `archive/`.

## Materials

- **PETG for hard parts, TPU for tyres.** PLA doesn't stick to PETG or TPU. Keep them as separate parts, or join them in one part only with **beam interlocking** and a joint test first. See [interlocking.md](references/interlocking.md).
- **PLA is only used as support under PETG.** It peels off because it doesn't stick. For the same reason, **a PETG part must never stand on PLA**, or it comes loose.
- **Print the whole support in PLA**, not just the top layers. PETG support turned into welded, stringy spaghetti.
- **No prime tower** when mixing PETG and PLA. Its layers don't stick and it falls apart.
- **PETG at 240 °C.** Hotter oozes. Colder (235 °C) lost bed adhesion 4 times in a row.
- **Strings? Dry the PETG** (65 °C, 4 to 6 hours). Don't fix strings by cooling the nozzle.
- **Bed 70 °C for the first layer, then 65 °C**, so the PLA support stays firm.
- **Clean the plate** with dish soap and water, then alcohol. Glue stick helps small PETG parts.

## Shape rules

- **Keep the main body one piece.** Reduce support with settings, not by splitting it.
- **Small details become separate inserts** that print flat and press in. Give each insert one cut-off corner so it fits only one hole, one way. PETG press fits need about **0.2 mm per side** plus a lead-in bevel on the hole's hidden edge.
- **Tune on the cheap part, never the big one.** Keep the big part's hole at the proven size and put every fit or look adjustment on the insert, so a bad guess costs one small reprint. Print **3 sizes** of an insert in the test (and the kit), marked by 1/2/3 dimples on a hidden top face (never on the bed face), so each printer picks the one that fits (the user's idea, GT3 RS 2026-11-27).
- **Name every generated part so the script's rules still recognise it.** A name-based rule (foot ring unless the name has `_louvre_`) silently added a ring to new insert variants twice. Check every part's volume and look at the plate.
- **To hide an insert's outline:** print it in the colour around it, and narrow the gap only in the top 0.5 mm of the hole (0.1 mm; keep 0.2 below). Keep inserts off colour boundaries of a multi-colour body.
- **Settings live in the 3MF.** Tell the person to answer Orca's "save changes?" with Don't save when switching files (Save overwrites their own preset), and to use Save as for a reusable filament preset.
- **A gap alone is loose: add crush ribs.** With 0.2 mm all round the insert slides in but falls out. Put small vertical half-round ribs on the straight sides that reach about 0.1 mm into the hole wall; keep the 0.2 mm gap everywhere else. End the ribs below the outer surface so they never show.
- **A stop must follow the surface it presses against.** A flat flange under a sloped skin touches only along its low edge, so the insert rocks and sits loose. Make the flange top follow the skin (a wedge with a flat bottom, so it still prints flat) and keep it off steep, unsupported, rough areas.
- **Lead-ins must be 45° or steeper and follow the surface.** A shallow bevel (18°) is an overhang: under a support blocker it droops into the hole and catches the insert. A bevel placed at one flat height is missing wherever the skin is higher.
- **Flat bottoms only.** No engraved marks on the side that touches the bed.
- **Every part needs a real footprint.** Thin edges lift. Add a flat ring or flange, or a brim on both sides.
- **Keep support out of holes** that open to the outside: a `support_blocker` part (model_settings subtype) over the hole, or PLA grows up inside it and has to be picked out. Make the blocker **the hole only** (offset slightly inside): a blocker reaching past the hole leaves the skin's underside round it unsupported, and it sags into strings right where the insert's flange lands.
- **Test pieces cut from a shell stand on walls:** give the cut patch thin vertical walls down to the bed instead of an odd sliced shape.
- **Don't print tiny parts alone on a plate.** They print better next to bigger parts.
- **Big enough for a 0.4 mm nozzle:** letters at least 0.6 mm wide, thin plates at least 0.6 mm, shells that must not bend about 2 mm.
- **Check every part** for collisions and closed meshes before export.

## Good settings for a PETG shell on PLA support

| What | Setting |
|---|---|
| Support | Normal, snug, from build plate only, 35 to 45°, base pattern **rectilinear grid** |
| Support material | All PLA, 3 to 4 interface layers, 0.08 mm gap to the part |
| Shell | Enough walls to fill the skin, 6 top layers, outer wall 40 mm/s, gap fill 30 mm/s, fan 40 to 70 % |
| Top surface | Fine layers (0.08 mm) on gentle curves, **no ironing on PETG**. Leftover lines: sand and prime |

## When a print fails

Look it up in the [print log](references/print-log.md): what we saw, why it happened, what fixed it.
Ask for a photo and **when** it failed. If the first layer matches a print that worked, suspect the plate before the file.

## Learning loop (after every print, good or bad)

1. **Log it.** Add a row to [print-log.md](references/print-log.md): date, what printed, what we saw, the cause, the fix. Successes go in the "Worked" table: they are the new known-good baseline.
2. **Turn a new lesson into a rule.** Add one line to the checklist, and update the rules above if they were wrong. Delete a rule that turned out wrong instead of adding a contradicting one.
3. **Teach the guard.** If a script could have caught it, add the check to `check_3mf.py` or `check_gcode.py` and a case in `tests/test_guards.py` that reproduces it. Run `python3 tests/test_guards.py`: all must pass.
4. **Add an eval** in `evals/evals.json` if the mistake came from a request (for example "lower the temperature to stop strings").
5. **Save it.** Commit and push the brain repo so every machine has it.

The known-good values in the guards (`--petg-temp`, `--min-area`) come from the "Worked" table. Change them there first, then in the scripts.

## Talking to the person

- Give the full path of every file, and say which one to open.
- Reply in their language (often Hebrew).
- Say what you checked in the slice and what you are only guessing.
