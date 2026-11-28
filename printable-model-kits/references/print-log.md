# Print log

Every test print result, good or bad: what we saw, the real cause, and the fix.
**Add a row after every print** (see "Learning loop" in SKILL.md). Newest at the bottom.

The rows below are an anonymised starting baseline from a car-kit project (PETG body, TPU parts, PLA support, multi-colour). Keep what applies to your printer, delete the rest, and add your own.

## Worked (keep these as the known-good baseline)

| Print | Settings that made it work |
|---|---|
| Roof and hood test, all-PLA support | PLA grid support, foot ring, no prime tower, bed 65 °C, PETG 240 °C. Support came off in one block |
| Thicker roof and hood test | Fan 40 to 70 %, outer wall 40, gap fill 30 mm/s, 0.08 mm layers, no ironing. Smooth tops |
| First insert fit test | Inserts on the same plate as the body pieces, PETG 240 °C, retraction 1.5 mm, first layer 30 mm/s |
| Flanged inserts + opening pieces (one plate) | Straight-sided inserts printed on a flat 1 mm flange (no supports near them), foot ring under every body piece, PLA grid support, PETG 240 °C, dried PETG. All inserts crisp; body pieces complete. Underside over the support still rough (hidden inside) and PLA left in the openings to pick out |
| Insert edge look | 0.1 mm gap in the top 0.5 mm of the hole only (rest 0.2): outline shows least. Use the body's colour for inserts |
| Insert fit v3: slides in and grips well | 0.2 mm gap, crush ribs biting 0.1 mm, a wedge flange whose top follows the skin, a 45° lead-in following the skin, a support blocker only inside the hole |

## Failed

| What we saw | Real cause | Fix |
|---|---|---|
| Rough, stepped roof and hood on the first body print | Draft profile: 0.28 mm layers, 2 walls, 1 % infill, 200 mm/s | Per-object settings on the body: fine layers, walls that fill the skin, slow outer wall |
| PETG support welded to the part, torn underside | Tree supports put only a little PLA interface on curved ceilings, so PETG support touched PETG | Normal snug support, then all-PLA support |
| PLA came off as one sheet, but PETG support under it was stringy spaghetti | PETG support body strings and sticks to itself | Print the whole support in PLA |
| PLA support lines fell over into strings | Bed 75 °C (from the PETG) left PLA soft, and the "rectilinear" base is loose parallel walls | Bed 65 °C, base pattern rectilinear grid, solid first support layer |
| Prime tower fell apart, print stopped | Tower alternates PETG and PLA layers, which don't stick | Turn the prime tower off |
| Test piece lifted | It stood on 4 thin pillar stubs | Flat foot ring around the test piece |
| Brim lifted on the first layer, file unchanged from a good print | Dirty plate | Wash with soap, then alcohol; glue stick |
| PLA stuck to PETG at the steep ends of a curve | 0 mm gap and side contact | 0.08 mm top gap, 0.7 mm side gap |
| Scarred, fuzzy top surface | Ironing on PETG | Ironing off |
| Rough, lumpy top surface | Fan at 15 %, gap fill at 250 mm/s | Fan 40 to 70 %, gap fill 30 mm/s |
| Contour lines on a gentle curve | Layer steps, an FDM limit | Fine layers, then sand and prime |
| Blobby patches around tiny slots | Slots 1.4 mm wide on a slope | Removed them; made separate inserts |
| Inserts came loose after a few layers | Engraved mark on the bed face | No marks on the bottom |
| Inserts failed 4 times alone on their plate | Tiny parts alone, plus 235 °C, more retraction, slow first layer | Back to 240 °C and profile values, inserts share a plate with bigger parts |
| Inserts came loose, body pieces blobby on PLA | PLA support printed around the inserts' leaning sides; body pieces had no foot ring (script bug) | Straight-sided inserts with a flat flange, foot ring on every piece |
| Long strings everywhere | Wet PETG | Dry it, 65 °C for 4 to 6 hours |
| Insert sat too deep, "doesn't fit" | The test piece's walls were cut too close and hit the insert's flange (3.2 mm³ overlap), so it couldn't seat; also tight 0.12 mm clearance | Bigger test box, clearance 0.2 mm per side, and the test script now checks insert vs test piece overlap = 0 before writing |
| Insert stiff, stopped short (slats below the surface) | 0.12 mm gap too tight for PETG, square hole edge catches | 0.2 mm gap per side and a hidden 0.45 mm lead-in bevel on the inside edge of each hole |
| Inserts go in, but not smoothly; one insert loose and rocks; rough strings round the holes inside | Flat flange under a sloped skin touched only the rough low edge; the 18° lead-in was an unsupported overhang (support blocker 0.6 mm past the hole) and sagged into the hole; no grip, only clearance | Wedge flange that follows the skin, 45° lead-in that follows the skin, blocker only inside the hole, crush ribs biting 0.1 mm. check_fit checks the ribs |
| First full body print: spaghetti at a corner on the first layers | Shell stands on a thin 2.2 mm edge; body had only a 4 mm outer brim, while every test that stuck had a 6 mm inner+outer brim | Brim outer_and_inner 6 mm, gap 0; wash plate + glue stick along the outline; watch the first 3 layers. (Orca ignores per-object initial_layer_speed: the first layer runs at the process value) |
| Body print 2 (correct file, inner+outer brim): a corner lifted above 2 mm and was knocked off; strings | Fan 40 % from layer 4 on PETG, and the printer's single part fan ran 100 % for the PLA support every layer: a 190 mm thin PETG shell cools, shrinks and its corners lift. Small tests never showed it | Fan off 3 layers, ramp to full by layer 20 (~3 mm) for PETG and PLA; glue stick; dry the PETG |
| Body print 3 finished but a near-flat PETG area turned to spaghetti; PLA support under it shredded; one coloured part came off along its seam | A near-flat (~11 deg) ceiling printed onto PLA it doesn't bond to; overhang lines at 100 % fan curled, the nozzle hit them and tore the support. That zone (18-23 mm up) was never in a test: the tests started at 24-26 mm. Seam: two colour parts meeting edge to edge on a 2.2 mm shell is weak | Overhang fan 60 % on PETG, beam interlocking on the body object, a test cut from the real body covering that zone before the next full print |

## Patterns

- **The fit problems could all have been caught before printing.** The flange hitting the test piece's walls, the 0.12 mm gap, and later an insert that couldn't go straight in past a side wall (and a flange touching a tyre) were all in the model. We checked "no collision when seated" and stopped there. We never checked the gap, the path in, or the test piece itself. `check_fit.py` now checks all four, and found the last two before they were printed.

- **Clearance is half a fit.** A fit also needs a stop that bears over its whole face, a lead-in that prints (≥45°), and something that grips (crush ribs). Check what the hole's surroundings look like as PRINTED (support or droop), not only as modelled.

- **A test only proves the zone it covers.** Check that the test crop includes every hard zone of the real part (lowest, flattest ceilings; colour seams), not just the visible top.

- **Big parts warp where small tests don't.** Cooling that makes small test pieces crisp lifts the corners of a long thin shell. Ramp the fan up over the first few mm on big parts.

- When several things change at once, you can't tell which one broke it. Change one.
- A fix against strings (colder, more retraction) made adhesion worse. Drying is the safe fix.
- Small parts and thin edges fail first. Give them footprint and company.
