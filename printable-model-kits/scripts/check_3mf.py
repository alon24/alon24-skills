#!/usr/bin/env python3
"""Pre-print check for an Orca 3MF project (before slicing).

Usage: python3 check_3mf.py kit.3mf [--petg-temp 240]

Reads Metadata/project_settings.config and Metadata/model_settings.config
and prints PASS / CHECK / FAIL lines. Exit code 1 if anything FAILs.
"""
import argparse, json, sys, zipfile
import xml.etree.ElementTree as ET
from collections import Counter

ap = argparse.ArgumentParser()
ap.add_argument("file")
ap.add_argument("--petg-temp", type=float, default=240)
a = ap.parse_args()

z = zipfile.ZipFile(a.file)
names = z.namelist()
proj = json.loads(z.read("Metadata/project_settings.config")) if "Metadata/project_settings.config" in names else {}
model = ET.fromstring(z.read("Metadata/model_settings.config")) if "Metadata/model_settings.config" in names else None

def lst(v): return v if isinstance(v, list) else [v]
ftypes = [t.upper() for t in lst(proj.get("filament_type", []))]
def fam(ext):  # extruder numbers are 1-based in Orca
    try: return ftypes[int(ext) - 1]
    except (ValueError, IndexError): return "?"
def on(v): return str(lst(v)[0]).strip().lower() in ("1", "true")

results = []
def rule(st, tx): results.append((st, tx))
print("Filaments:", ", ".join(f"{i+1}={f}" for i, f in enumerate(ftypes)) or "unknown")

g_layer = str(lst(proj.get("layer_height", ""))[0])
g_support_fil = str(lst(proj.get("support_filament", "0"))[0])
g_iron = str(lst(proj.get("ironing_type", "no ironing"))[0])
prime = on(proj.get("enable_prime_tower", "0"))
RISKY = {"support_top_z_distance", "support_bottom_z_distance", "support_interface_spacing"}

used = set()          # extruders used by parts or supports
objnames = []
for o in (model.iter("object") if model is not None else []):
    meta = {m.get("key"): m.get("value") for m in o.findall("metadata")}
    name = meta.get("name", o.get("id"))
    objnames.append(name)
    obj_ext = meta.get("extruder", "1")
    exts, nparts = set(), 0
    for p in o.iter("part"):
        if p.get("subtype", "normal_part") != "normal_part": continue
        nparts += 1
        pm = {m.get("key"): m.get("value") for m in p.findall("metadata")}
        exts.add(pm.get("extruder") or obj_ext)
    exts = exts or {obj_ext}
    used |= exts
    fams = {fam(e) for e in exts}
    if (len(fams) > 1 and any("PLA" in f for f in fams)) or {"PETG", "TPU"} <= fams:
        if on(meta.get("interlocking_beam", proj.get("interlocking_beam", "0"))):
            rule("CHECK", f"{name}: joins {sorted(fams)} with beam interlocking. Print a joint test piece first")
        else:
            rule("FAIL", f"{name}: joins {sorted(fams)}, which don't bond, without beam interlocking")
    supports = on(meta.get("enable_support", proj.get("enable_support", "0")))
    if supports:
        sf = meta.get("support_filament", g_support_fil)
        if sf and sf != "0": used.add(sf)
        if "PETG" in fams and any("PLA" in f for f in ftypes) and (sf in ("", "0") or "PLA" not in fam(sf)):
            rule("CHECK", f"{name}: supports on, but the support body is not printed in PLA")
        if nparts > 1:
            rule("CHECK", f"{name}: supports on for all {nparts} parts of this object. Any part that should print "
                          "without support (inserts, small flat parts) must be its own object with supports off")
    bad = RISKY & meta.keys()
    if bad:
        rule("CHECK", f"{name}: own support gaps {sorted(bad)}. Fine if intended, but they override the project's")
    if prime and meta.get("layer_height", g_layer) != g_layer:
        rule("FAIL", f"{name}: layer height {meta['layer_height']} differs from {g_layer} with prime tower on (Orca refuses to slice)")
    if meta.get("ironing_type", g_iron) not in ("no ironing", "") and "PETG" in fams:
        rule("CHECK", f"{name}: ironing on a PETG part (it scarred PETG tops)")
for n, c in Counter(objnames).items():
    if c > 1: rule("FAIL", f"object name '{n}' used {c} times: Orca matches objects by name")

used_fams = {fam(e) for e in used}
if prime and any("PLA" in f for f in used_fams) and any(f in ("PETG", "TPU") for f in used_fams):
    rule("FAIL", "prime tower is on and the project prints PLA and PETG: the tower falls apart, turn it off")
temps = lst(proj.get("nozzle_temperature", []))
for e in sorted(used):
    i = int(e) - 1
    if 0 <= i < len(temps) and fam(e) == "PETG" and abs(float(temps[i]) - a.petg_temp) > 2:
        rule("CHECK", f"filament {e} PETG nozzle {temps[i]} C, last known-good is {a.petg_temp:.0f} C")

print()
if not results: print("PASS  all automatic checks")
for st, tx in results: print(f"{st:<5} {tx}")
sys.exit(1 if any(st == "FAIL" for st, _ in results) else 0)
