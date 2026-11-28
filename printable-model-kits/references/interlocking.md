# Joining materials that don't bond (beam interlocking)

PLA does not bond to PETG or TPU, and PETG bonds only weakly to TPU. Normally keep them as separate parts.
When one part really must combine them (a TPU grip on a PLA or PETG frame, soft tyres printed on a hard rim), use Orca's **beam interlocking**. Orca grows small crossing beams from each material into the other near the joint, so they hook together mechanically instead of relying on glue-like bonding.

## When to use it

- Use it: TPU + PLA, TPU + PETG, PLA + PETG in **one object** where the joint carries load or must not peel.
- Don't use it: when a press fit, a clip, or a separate part would do. That is simpler and always works.
- Never for supports. The PLA-under-PETG support trick relies on the materials **not** bonding.

## How to set it up in Orca

1. Put both materials in **one object** as separate parts (right-click the object, Add part), each part on its own filament.
2. In the process settings (Others / Multimaterial section, names can vary a little between Orca versions) turn on **Use beam interlocking** (`interlocking_beam`).
3. Starting values (Orca defaults, ported from Cura):

| Setting | Key | Start with |
|---|---|---|
| Beam width | `interlocking_beam_width` | 0.8 mm (at least 2 nozzle widths) |
| Direction | `interlocking_orientation` | 22.5° |
| Beam layers | `interlocking_beam_layer_count` | 2 |
| Depth into each part | `interlocking_depth` | 2 cells |
| Keep away from the outside | `interlocking_boundary_avoidance` | 2 cells |

4. Check the slice preview: you should see a woven pattern of both colours along the joint, and nothing on the outside surface.

## Design rules for an interlocked joint

- The joint needs **room**: each side at least about 3 mm thick (depth plus boundary avoidance), or Orca leaves out the beams.
- A **large flat contact area** is better than a thin line. Add a lip or flange at the joint if needed.
- Temperatures must suit both: PETG 240 °C and TPU 220 to 240 °C are close; PLA and PETG need a bed that keeps PLA firm (65 °C) and PETG stuck.
- TPU goes slow (15 to 25 mm/s) with low retraction; print the joint at TPU speed.
- No prime tower if one of the materials is PLA mixed with PETG (it falls apart). With a multi-nozzle printer, use its ooze prevention.

## Test first

Always print a **small joint test** before the real part: two blocks, about 20 × 20 × 6 mm, one in each material, interlocked across one face. Pull and bend it by hand. Log the result in [print-log.md](print-log.md).
Start from the defaults above and change one setting at a time (first beam width, then depth).

The guards know about it: `check_3mf.py` and `check_gcode.py` fail a part that joins non-bonding materials **without** beam interlocking, and ask for a joint test when it is on.
