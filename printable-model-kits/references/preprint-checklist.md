# Pre-print checklist

Check every item in the **sliced** file before anyone prints it. If one fails, fix it and slice again.
Each line comes from a real failed print.

## 1. The slice

- [ ] **It slices with no errors or warnings.**
- [ ] **One change at a time.** Compare with the last file that printed well. List what changed. If more than one thing changed, say so and why.
- [ ] **Temperatures match the last good print:** PETG 240 °C, bed 70 °C first layer then 65 °C. Retraction and first layer speed are the profile's own values. (Lower temperature, more retraction and a slower first layer together caused 4 failures.)

## 2. Materials

- [ ] **No part joins PLA with PETG or TPU** (or PETG with TPU), unless beam interlocking is on and a joint test passed.
- [ ] **No PLA under or around a PETG part**, except the support under a ceiling on purpose. Look at the first layers of every small part: if any PLA support is printed around it, change the shape so it needs none.
- [ ] **The support is printed by the PLA tool**, not PETG.
- [ ] **No prime tower** when PETG and PLA share a plate.

## 3. Sticking to the bed

- [ ] **Every part has a real flat footprint**, at least about 150 mm² (the flanged inserts have 244 to 586 mm²). A thin edge or a few pillar stubs are not enough: add a ring, flange or brim.
- [ ] **No engraved or raised marks on the bottom face.**
- [ ] **Tiny parts are not alone on a plate.** Put them next to bigger parts.

## 4. Supports

- [ ] **Supports only where you meant them.** Look at the preview: nothing on visible outside surfaces, nothing on parts that should print without support.
- [ ] **The support base is a crossing grid** (rectilinear grid), not loose parallel walls.
- [ ] **No per-object support gap** that overrides the person's own support setup.

## 5. Shape

- [ ] Nothing thinner than the nozzle can print (letters 0.6 mm or more).
- [ ] No collisions between parts and every mesh is closed.
- [ ] Inserts have a keyed corner and the agreed clearance.
- [ ] **`check_fit.py` passes for every insert**, against the full part AND against its test piece: seated overlap 0, side gap ≥ 0.2 mm, path clear for the insert's whole length, key (turned 180° it doesn't fit).
- [ ] **The insert's stop (flange) follows the surface it presses on**, lead-ins are 45° or steeper, crush ribs bite 0.05 to 0.2 mm, and check_fit got every body region the hole touches.
- [ ] **Someone can actually reach the hole** in the full model from the side the insert goes in, and nothing that moves (wheels) is in the way.

## 6. Hand-over

- [ ] Test print first if anything is new or risky.
- [ ] Tell the person: file path, plate, print time, grams per filament, and what you checked.
- [ ] Old files moved to `archive/`, nothing overwritten.

## Automatic guards

`scripts/check_3mf.py` (the project) and `scripts/check_gcode.py` (the slice) check most of sections 1 to 4. Any FAIL: don't print.
Still check by eye: supports only where intended, nothing on outside surfaces, no marks on bottoms, shape rules.
