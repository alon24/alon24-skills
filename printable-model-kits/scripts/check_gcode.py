#!/usr/bin/env python3
"""Pre-print check for an Orca / Snapmaker Orca gcode file.

Usage:
  python3 check_gcode.py plate_1.gcode [--petg-temp 240] [--min-area 150]
                         [--no-support NAME ...]

Prints a short report and a PASS / CHECK / FAIL line per rule.
--no-support NAME: objects whose name contains NAME must have no support.
"""
import argparse, math, re, sys
from collections import defaultdict

ap = argparse.ArgumentParser()
ap.add_argument("gcode")
ap.add_argument("--petg-temp", type=float, default=240)
ap.add_argument("--min-area", type=float, default=150, help="first-layer mm2 per object")
ap.add_argument("--no-support", action="append", default=[])
ap.add_argument("--small-part", type=float, default=1000, help="mm2; smaller PETG parts must not have PLA support near the bed")
a = ap.parse_args()

lines = open(a.gcode, errors="replace").read().splitlines()

# Filament types per tool, from Orca's config block at the end of the file.
ftypes, interlock = [], False
for ln in lines:
    m = re.match(r";\s*filament_type\s*=\s*(.+)", ln)
    if m:
        ftypes = [t.strip().upper() for t in m.group(1).split(";")]
    m = re.match(r";\s*interlocking_beam\s*=\s*(\S+)", ln)
    if m:
        interlock = m.group(1) in ("1", "true")
def fam(t):
    return ftypes[t] if t < len(ftypes) else "?"

tool, obj, ftype, layer, width = 0, "-", "?", 0, 0.42
x = y = e = 0.0
relative_e = False
ext = defaultdict(float)          # (obj, type, tool) -> mm of path
first_area = defaultdict(float)   # obj -> mm2 on layer 1
early_pla_support = defaultdict(float)  # obj -> PLA support mm on layers 1-3
nozzle = defaultdict(set)         # tool -> temps
bed = []                          # (layer, temp)
fans = set()

for ln in lines:
    s = ln.strip()
    if s.startswith(";"):
        if s.startswith(";LAYER_CHANGE"):
            layer += 1
        m = re.match(r";\s*(?:TYPE|FEATURE):\s*(.+)", s)
        if m: ftype = m.group(1).strip()
        m = re.match(r";\s*WIDTH:\s*([\d.]+)", s)
        if m: width = float(m.group(1))
        m = re.match(r";\s*(?:start printing object|printing object)[^:]*:?\s*(.*)", s)
        if m and m.group(1): obj = m.group(1).strip()
        continue
    code = s.split(";")[0].split()
    if not code: continue
    c = code[0].upper()
    if c.startswith("EXCLUDE_OBJECT_START"):
        m = re.search(r"NAME=(\S+)", s); obj = m.group(1) if m else obj; continue
    if c.startswith("EXCLUDE_OBJECT_END"):
        obj = "-"; continue
    if re.fullmatch(r"T\d+", c):
        tool = int(c[1:]); continue
    p = {w[0].upper(): w[1:] for w in code[1:] if len(w) > 1}
    if c == "M83": relative_e = True
    elif c == "M82": relative_e = False
    elif c in ("M104", "M109") and "S" in p:
        t = int(p["T"]) if "T" in p else tool
        if float(p["S"]) > 0: nozzle[t].add(float(p["S"]))
    elif c in ("M140", "M190") and "S" in p:
        bed.append((layer, float(p["S"])))
    elif c == "M106" and "S" in p:
        fans.add(round(float(p["S"]) / 255 * 100))
    elif c in ("G0", "G1", "G2", "G3"):
        nx, ny = float(p.get("X", x)), float(p.get("Y", y))
        de = 0.0
        if "E" in p:
            ev = float(p["E"]); de = ev if relative_e else ev - e
            if not relative_e: e = ev
        if de > 0 and c != "G0":
            d = math.hypot(nx - x, ny - y)
            ext[(obj, ftype, tool)] += d
            if layer <= 1: first_area[obj] += d * width
            if layer <= 3 and "support" in ftype.lower() and "PLA" in fam(tool):
                early_pla_support[obj] += d
        x, y = nx, ny

MIN_MM = 1.0           # mm of path below which an entry is just a marker (unretract after a tool change)
STANDBY_BELOW = 200    # nozzle temps under this are idle/standby, not print temperatures
results = []
def rule(status, text): results.append((status, text))

types_on_plate = {fam(t) for (_, _, t), mm in ext.items() if mm >= MIN_MM}
mixed = any("PLA" in f for f in types_on_plate) and any(f in ("PETG", "TPU") for f in types_on_plate)

# Report
print(f"Filaments per tool: {', '.join(f'T{i}={f}' for i, f in enumerate(ftypes)) or 'unknown'}")
print(f"Layers: {layer}   Bed: {sorted(set(bed))}   Fan %: {sorted(fans)}")
for t in sorted(nozzle): print(f"T{t} ({fam(t)}) nozzle: {sorted(nozzle[t])}")
objs = sorted({o for (o, _, _) in ext})
print("\nPer object (mm of extrusion path):")
for o in objs:
    rows = [(ty, t, mm) for (oo, ty, t), mm in ext.items() if oo == o]
    print(f"  {o}   first layer ~{first_area[o]:.0f} mm2")
    for ty, t, mm in sorted(rows):
        print(f"     {ty:<22} T{t} {fam(t):<5} {mm:9.0f}")

# Rules
for o in objs:
    if o == "-": continue
    # ignore near-zero entries: after a tool change Orca often leaves a type marker with only an unretract (no real path)
    part_fams = {fam(t) for (oo, ty, t), mm in ext.items() if oo == o and mm >= MIN_MM and "support" not in ty.lower()
                 and "prime" not in ty.lower() and "brim" not in ty.lower() and "skirt" not in ty.lower()}
    if (any("PLA" in f for f in part_fams) and len(part_fams) > 1) or {"PETG", "TPU"} <= part_fams:
        if interlock:
            rule("CHECK", f"{o}: joins {sorted(part_fams)} with beam interlocking. Print a joint test piece first")
        else:
            rule("FAIL", f"{o}: joins {sorted(part_fams)}, which don't bond, without beam interlocking")
    if first_area[o] < a.min_area:
        rule("CHECK", f"{o}: small first-layer footprint ~{first_area[o]:.0f} mm2 (< {a.min_area}); add a ring, flange or brim")
    sup = sum(mm for (oo, ty, t), mm in ext.items() if oo == o and "support" in ty.lower())
    if any(n in o for n in a.no_support) and sup > 0:
        rule("FAIL", f"{o}: should have no support but has {sup:.0f} mm")
    if early_pla_support[o] > 0 and "PETG" in part_fams and first_area[o] < a.small_part:
        rule("FAIL", f"{o}: small PETG part (~{first_area[o]:.0f} mm2) with PLA support on layers 1-3: "
                     "it will come loose. Change the shape so it needs no support")
for (o, ty, t), mm in ext.items():
    if "support" in ty.lower() and mixed and "PLA" not in fam(t) and mm >= MIN_MM:
        rule("CHECK", f"{o}: {ty} printed by T{t} ({fam(t)}), not PLA"); break
if mixed and any("prime" in ty.lower() for (_, ty, _) in ext):
    rule("FAIL", "prime tower with PETG and PLA on one plate: turn it off")
for t, temps in nozzle.items():
    temps = {v for v in temps if v >= STANDBY_BELOW}     # lower values are ooze-prevention standby / preheat steps
    if fam(t) == "PETG" and any(abs(v - a.petg_temp) > 2 for v in temps):
        rule("CHECK", f"T{t} PETG at {sorted(temps)} C, last known-good is {a.petg_temp:.0f} C")
if mixed and any(v > 70 for (l, v) in bed if l > 1):
    rule("CHECK", f"bed above 70 C after layer 1 with PLA support: {sorted(set(bed))}")

print()
if not results: print("PASS  all automatic checks")
for st, tx in results: print(f"{st:<5} {tx}")
print("\nAlso check by eye: supports only where intended, no marks on bottoms, tiny parts not alone.")
sys.exit(1 if any(st == "FAIL" for st, _ in results) else 0)
